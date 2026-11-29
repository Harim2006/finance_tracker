
"""Apply versioned SQL Server database migrations."""

import os
from pathlib import Path

from dotenv import load_dotenv

from sql_connection import connect_with_retry, parse_database_url


ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")


DATABASES = {
    "budget_db": ROOT / "services" / "budget" / "migrations",
    "bills_db": ROOT / "services" / "bills" / "migrations",
}


def local_migration_config(database_name):
    return {
        "server": os.getenv("DB_HOST", "127.0.0.1"),
        "port": os.getenv("DB_PORT", "1433"),
        "user": os.getenv("MIGRATION_DB_USER", "sa"),
        "password": os.environ["MSSQL_SA_PASSWORD"],
        "database": database_name,
    }


def run_migrations(database_name, migrations_dir, connection_url=None):
    """Apply one service's migrations using only that service's database."""

    migrations = sorted(migrations_dir.glob("*.sql"))
    if not migrations:
        raise ValueError(f"No SQL migrations found for {database_name}")
    config = (
        parse_database_url(connection_url)
        if connection_url
        else local_migration_config(database_name)
    )
    connection = connect_with_retry(config, autocommit=False)

    try:
        cursor = connection.cursor()

        # A replacement revision can overlap the old one during a rollout.
        # The connection owns this database-scoped lock across the commits below.
        cursor.execute("""
            DECLARE @result int;
            EXEC @result = sys.sp_getapplock
                @Resource = 'finance-tracker-schema-migrations',
                @LockMode = 'Exclusive',
                @LockOwner = 'Session',
                @LockTimeout = 8000;
            IF @result < 0
                THROW 51000, 'Could not acquire the schema migration lock.', 1;
        """)

        cursor.execute("""
            IF OBJECT_ID('dbo.schema_migrations', 'U') IS NULL
            BEGIN
                CREATE TABLE dbo.schema_migrations (
                    version NVARCHAR(255) PRIMARY KEY,
                    applied_at DATETIME2 NOT NULL
                        DEFAULT SYSUTCDATETIME()
                );
            END;
        """)

        connection.commit()

        for migration in migrations:
            cursor.execute(
                """
                SELECT version
                FROM dbo.schema_migrations
                WHERE version = %s
                """,
                (migration.name,),
            )

            if cursor.fetchone():
                print(
                    f"[{database_name}] "
                    f"Skipped {migration.name} (already applied)"
                )
                connection.commit()
                continue

            print(f"[{database_name}] Applying {migration.name}")

            sql = migration.read_text(encoding="utf-8-sig")

            cursor.execute(sql)

            cursor.execute(
                """
                INSERT INTO dbo.schema_migrations (version)
                VALUES (%s)
                """,
                (migration.name,),
            )

            connection.commit()

            print(f"[{database_name}] Migration successful")

    except Exception:
        connection.rollback()
        print(f"[{database_name}] Migration failed; rolled back")
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    azure_urls = {
        "budget_db": os.getenv("BUDGET_MIGRATION_DATABASE_URL"),
        "bills_db": os.getenv("BILLS_MIGRATION_DATABASE_URL"),
    }
    for database, directory in DATABASES.items():
        run_migrations(database, directory, azure_urls[database])

    print("All database migrations completed successfully.")
