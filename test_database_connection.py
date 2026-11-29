import importlib.util
import os
import pathlib
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = pathlib.Path(__file__).parent


def load_database_module(service):
    path = ROOT / "services" / service / "database.py"
    name = f"{service}_database_under_test"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DatabaseConnectionContractTests(unittest.TestCase):
    def test_encoded_credentials_and_azure_tls_are_parsed(self):
        url = (
            "mssql://budget%5Fuser:p%40ss%3Aword@server.database.windows.net:1433/"
            "budget-db?encrypt=true&trustservercertificate=false"
        )
        for service in ("budget", "bills"):
            config = load_database_module(service).parse_database_url(url)
            self.assertEqual(config["user"], "budget_user")
            self.assertEqual(config["password"], "p@ss:word")
            self.assertEqual(config["database"], "budget-db")
            self.assertEqual(config["encryption"], "require")

    def test_certificate_bypass_is_rejected(self):
        module = load_database_module("budget")
        with self.assertRaisesRegex(ValueError, "certificate"):
            module.parse_database_url(
                "mssql://user:password@server/db?encrypt=true&trustservercertificate=true"
            )

    def test_azure_urls_require_encryption(self):
        for service in ("budget", "bills"):
            with self.subTest(service=service), self.assertRaisesRegex(ValueError, "require TLS"):
                load_database_module(service).parse_database_url(
                    "mssql://user:password@server.database.windows.net/db?encrypt=false"
                )

    def test_azure_adapter_requires_trust_and_keeps_dictionary_cursor_contract(self):
        from db.azure_driver import connect_azure

        driver = Mock()
        raw_cursor = driver.connect.return_value.cursor.return_value
        raw_cursor.description = [("id",)]
        raw_cursor.fetchone.return_value = (17,)
        config = {
            "server": "server.database.windows.net", "port": 1433,
            "database": "budget-db", "user": "budget_user", "password": "fixture;}value",
        }
        with patch.dict(sys.modules, {"mssql_python": driver}):
            connection = connect_azure(
                config, login_timeout=5, timeout=10, as_dict=True, autocommit=False,
            )
        statement = driver.connect.call_args.args[0]
        self.assertIn("Encrypt=yes;TrustServerCertificate=no;", statement)
        self.assertIn("PWD={fixture;}}value};", statement)
        driver.pooling.assert_called_once_with(enabled=False)
        cursor = connection.cursor()
        cursor.execute("SELECT id FROM dbo.envelopes WHERE id = %s", (17,))
        raw_cursor.execute.assert_called_once_with(
            "SELECT id FROM dbo.envelopes WHERE id = ?", 17, use_prepare=True,
        )
        self.assertEqual(cursor.fetchone(), {"id": 17})

    def test_compose_environment_remains_supported(self):
        module = load_database_module("bills")
        with patch.dict(
            os.environ,
            {
                "DB_HOST": "sqlserver",
                "DB_PORT": "1433",
                "DB_USER": "bills_user",
                "DB_PASSWORD": "local-only",
                "DB_NAME": "bills_db",
            },
            clear=True,
        ):
            config = module.get_connection_config()
        self.assertEqual(config["server"], "sqlserver")
        self.assertEqual(config["user"], "bills_user")
        self.assertNotIn("encryption", config)

    def test_transient_connection_is_retried_with_backoff(self):
        module = load_database_module("budget")
        connection = object()
        failure = module.pymssql.OperationalError("40613 database paused")
        with patch.object(module.pymssql, "connect", side_effect=[failure, connection]) as connect:
            with patch.object(module.time, "sleep") as sleep:
                result = module.connect_with_retry({"server": "host"})
        self.assertIs(result, connection)
        self.assertEqual(connect.call_count, 2)
        sleep.assert_called_once_with(0.25)

    def test_permanent_authentication_failure_is_not_retried(self):
        module = load_database_module("bills")
        failure = module.pymssql.OperationalError("18456 Login failed for user")
        with patch.object(module.pymssql, "connect", side_effect=failure) as connect:
            with self.assertRaises(module.pymssql.OperationalError):
                module.connect_with_retry({"server": "host"})
        connect.assert_called_once()


if __name__ == "__main__":
    unittest.main()
