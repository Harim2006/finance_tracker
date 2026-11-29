"""Regression checks for local credential encoding and SQLite import input."""

from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import unquote

from dotenv import dotenv_values

from db.import_sqlite import ImportProblem, read_source
from scripts.configure_compose_urls import configure
from scripts.create_demo_sqlite import create_demo


FIXTURE = Path(__file__).parent / "scripts" / "sqlite_import_fixture.sql"


class LocalSqlSetupTests(unittest.TestCase):
    def test_url_generation_preserves_raw_settings_and_is_repeatable(self):
        with TemporaryDirectory() as folder:
            path = Path(folder, ".env")
            path.write_text(
                "BUDGET_DB_PASSWORD='Example:@/?#+%$[]'\n"
                "BILLS_DB_PASSWORD='Another:@/ %'\n# Retain this comment\n",
                encoding="utf-8",
            )
            with patch.dict("os.environ", {}, clear=True):
                configure(path)
                generated = path.read_bytes()
                configure(path)
            self.assertEqual(path.read_bytes(), generated)
            self.assertIn(b"# Retain this comment", generated)
            values = dotenv_values(path, interpolate=False)
            for service in ("BUDGET", "BILLS"):
                self.assertEqual(unquote(values[f"{service}_DB_URL_PASSWORD"]), values[f"{service}_DB_PASSWORD"])
            self.assertNotEqual(values["BUDGET_DB_URL_PASSWORD"], values["BILLS_DB_URL_PASSWORD"])

    def test_assignment_one_demo_seed_is_idempotent(self):
        with TemporaryDirectory() as folder:
            path = Path(folder, "demo.sqlite")
            create_demo(path)
            before = read_source(path)
            create_demo(path)
            self.assertEqual(read_source(path), before)
        self.assertEqual(
            {name: len(rows) for name, rows in before.items()},
            {"envelopes": 5, "transactions": 0, "envelope_history": 0,
             "category_rules": 8, "bills": 5, "bill_payments": 5},
        )
        self.assertIn("Groceries", {row[1] for row in before["envelopes"]})

    def test_import_validates_relationships_and_preserves_input(self):
        with TemporaryDirectory() as folder:
            path = Path(folder, "source.sqlite")
            with closing(sqlite3.connect(path)) as db:
                db.executescript(FIXTURE.read_text(encoding="utf-8"))
            before = path.read_bytes()
            data = read_source(path)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(data["envelopes"][0][-1], date(2025, 5, 1))
            self.assertEqual(data["envelopes"][0][3], Decimal("52.65"))
            self.assertEqual(data["bill_payments"][0][1], 701)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE bill_payments SET bill_id = 999")
            with self.assertRaisesRegex(ImportProblem, "foreign key"):
                read_source(path)
