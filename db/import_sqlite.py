"""Explicitly copy an Assignment 1 SQLite database into local SQL Server."""

import argparse
from contextlib import closing
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
import os
from pathlib import Path
import re
import sqlite3

import pymssql

if __package__:
    from .sql_connection import connect_with_retry
else:
    from sql_connection import connect_with_retry


TABLES = {
    "budget_db": {
        "envelopes": "id name monthly_allocation current_balance overspend_rule rollover_enabled created_at last_rollover_date",
        "transactions": "id envelope_id amount date description merchant category",
        "envelope_history": "id envelope_id month allocated spent rolled_over",
        "category_rules": "id merchant_pattern envelope_id priority",
    },
    "bills_db": {
        "bills": "id name amount frequency due_day category auto_pay next_due_date created_at active",
        "bill_payments": "id bill_id due_date paid_date amount_paid status",
    },
}
MONEY_COLUMNS = {
    "monthly_allocation", "current_balance", "amount", "allocated",
    "spent", "rolled_over", "amount_paid",
}
DATES = {"last_rollover_date", "next_due_date", "due_date", "paid_date"}
TIMESTAMPS = {"date", "created_at"}
FLAGS = {"rollover_enabled", "auto_pay", "active"}
NUMBERS = {"id", "envelope_id", "bill_id", "due_day", "priority"}


class ImportProblem(ValueError):
    pass


def normalize(column, value):
    if value is None:
        return None
    if column in MONEY_COLUMNS:
        number = Decimal(str(value))
        if not number.is_finite() or abs(number) >= Decimal("1e16"):
            raise ValueError("Invalid currency amount")
        normalized = number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if abs(normalized) >= Decimal("1e16"):
            raise ValueError("Currency exceeds target precision")
        return normalized
    if column in FLAGS:
        if value not in (0, 1):
            raise ValueError("Invalid flag")
        return int(value)
    if column in NUMBERS:
        if not isinstance(value, int) or not -(2**31) <= value < 2**31:
            raise ValueError("Invalid SQL Server integer")
        if column in {"id", "envelope_id", "bill_id"} and value < 1:
            raise ValueError("Invalid identifier")
        return value
    if column in DATES:
        text = str(value)
        if column == "last_rollover_date" and re.fullmatch(r"\d{4}-\d{2}", text):
            text += "-01"
        return date.fromisoformat(text)
    if column in TIMESTAMPS:
        result = datetime.fromisoformat(str(value))
        if result.tzinfo is not None:
            raise ValueError("Use the original SQLite timestamp without a zone")
        return result
    if not isinstance(value, str):
        raise ValueError("Invalid text")
    return value


def normalize_row(columns, row):
    return tuple(normalize(column, value) for column, value in zip(columns, row, strict=True))


def read_source(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as source:
        source.execute("BEGIN")
        if source.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ImportProblem("SQLite integrity check failed.")
        if source.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ImportProblem("SQLite contains an invalid foreign key.")
        data = {}
        for tables in TABLES.values():
            for table, specification in tables.items():
                columns = specification.split()
                fields = ", ".join(f"[{column}]" for column in columns)
                try:
                    rows = source.execute(f"SELECT {fields} FROM [{table}] ORDER BY id")
                    data[table] = [normalize_row(columns, row) for row in rows]
                except (ValueError, ArithmeticError, sqlite3.Error):
                    raise ImportProblem(f"Could not validate source rows for {table}.") from None
        return data


def copy_data(connection, source, dry_run):
    summary = {}
    inserts = []
    cursor = connection.cursor()
    try:
        cursor.execute("SET LOCK_TIMEOUT 10000")
        lock = "HOLDLOCK" if dry_run else "TABLOCKX, HOLDLOCK"
        for database, tables in TABLES.items():
            for table, specification in tables.items():
                columns = specification.split()
                fields = ", ".join(f"[{column}]" for column in columns)
                target = f"[{database}].[dbo].[{table}]"
                read_fields = ", ".join(
                    f"CONVERT(varchar(33), [{column}], 126)" if column in TIMESTAMPS else f"[{column}]"
                    for column in columns
                )
                cursor.execute(f"SELECT {read_fields} FROM {target} WITH ({lock})")
                existing = {row[0]: normalize_row(columns, row) for row in cursor.fetchall()}
                new_rows = []
                for row in source[table]:
                    if row[0] not in existing:
                        new_rows.append(row)
                    elif existing[row[0]] != row:
                        raise ImportProblem(f"Conflicting existing row in {table} for ID {row[0]}.")
                summary[table] = (len(new_rows), len(source[table]) - len(new_rows))
                if new_rows:
                    inserts.append((target, fields, len(columns), new_rows))

        if dry_run:
            connection.rollback()
        else:
            for target, fields, count, rows in inserts:
                parameters = ", ".join(["%s"] * count)
                cursor.execute(f"SET IDENTITY_INSERT {target} ON")
                values = [
                    tuple(value.isoformat() if isinstance(value, date) else value for value in row)
                    for row in rows
                ]
                cursor.executemany(f"INSERT INTO {target} ({fields}) VALUES ({parameters})", values)
                cursor.execute(f"SET IDENTITY_INSERT {target} OFF")
            connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="Compare rows without writing to SQL Server.")
    args = parser.parse_args()
    if os.getenv("DB_HOST") != "sqlserver" or os.getenv("DB_PORT", "1433") != "1433":
        raise SystemExit("Run the importer inside the local Compose db-init service.")
    password = os.getenv("MSSQL_SA_PASSWORD")
    if not password:
        raise SystemExit("The local SQL Server administrator password is required.")
    try:
        rows = read_source(args.source)
        with closing(connect_with_retry({
            "server": "sqlserver", "port": 1433, "user": "sa",
            "password": password, "database": "master",
        })) as connection:
            summary = copy_data(connection, rows, args.dry_run)
    except ImportProblem as error:
        raise SystemExit(str(error)) from None
    except (sqlite3.Error, pymssql.Error, ValueError, ArithmeticError, OSError) as error:
        # Driver messages can include row data or connection details.
        raise SystemExit(f"Import stopped ({type(error).__name__}). No rows were committed.") from None
    label = "would insert" if args.dry_run else "inserted"
    for table, (new, same) in summary.items():
        print(f"{table}: {label} {new}, identical {same}")


if __name__ == "__main__":
    main()
