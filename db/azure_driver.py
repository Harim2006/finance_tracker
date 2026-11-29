"""Azure SQL connections with the cursor interface used by the app and migrations."""

from contextlib import contextmanager
import logging
import re

import pymssql


@contextmanager
def translate_errors(driver):
    try:
        yield
    except driver.Error as error:
        if isinstance(error, driver.IntegrityError):
            error_type = pymssql.IntegrityError
        elif isinstance(error, (driver.OperationalError, driver.InterfaceError)):
            error_type = pymssql.OperationalError
        else:
            error_type = pymssql.DatabaseError
        detail = str(error)
        codes = re.findall(r"\((-?\d+)\)", detail)
        states = re.findall(r"\b(?:08S01|HYT00|HYT01)\b", detail)
        code = int(codes[0]) if codes else 0
        diagnostics = " ".join(dict.fromkeys(codes + states))
        raise error_type(code, f"Azure SQL driver error {diagnostics}".rstrip()) from None


class AzureCursor:
    def __init__(self, cursor, driver, as_dict):
        self._cursor = cursor
        self._driver = driver
        self._as_dict = as_dict

    @property
    def rowcount(self):
        return self._cursor.rowcount

    @property
    def description(self):
        return self._cursor.description

    def execute(self, statement, parameters=()):
        with translate_errors(self._driver):
            self._cursor.execute(
                statement.replace("%s", "?"), *parameters, use_prepare=bool(parameters)
            )

    def _record(self, row):
        if self._as_dict:
            return dict(zip((column[0] for column in self.description), row))
        return tuple(row)

    def fetchone(self):
        with translate_errors(self._driver):
            row = self._cursor.fetchone()
        return None if row is None else self._record(row)

    def fetchall(self):
        with translate_errors(self._driver):
            return [self._record(row) for row in self._cursor.fetchall()]

    def close(self):
        with translate_errors(self._driver):
            self._cursor.close()


class AzureConnection:
    def __init__(self, connection, driver, as_dict):
        self._connection = connection
        self._driver = driver
        self._as_dict = as_dict

    def cursor(self):
        with translate_errors(self._driver):
            return AzureCursor(self._connection.cursor(), self._driver, self._as_dict)

    def commit(self):
        with translate_errors(self._driver):
            self._connection.commit()

    def rollback(self):
        with translate_errors(self._driver):
            self._connection.rollback()

    def close(self):
        with translate_errors(self._driver):
            self._connection.close()


def _odbc_value(value):
    return "{" + str(value).replace("}", "}}") + "}"


def connect_azure(config, *, login_timeout, timeout, as_dict, autocommit):
    import mssql_python as driver

    # The adapter reports SQL diagnostics without connection or statement text.
    logging.getLogger("mssql_python").disabled = True
    driver.pooling(enabled=False)
    values = {
        "Server": f"tcp:{config['server']},{config['port']}",
        "Database": config["database"],
        "UID": config["user"],
        "PWD": config["password"],
    }
    fields = [f"{key}={_odbc_value(value)};" for key, value in values.items()]
    connection_string = "".join(fields) + "Encrypt=yes;TrustServerCertificate=no;"
    with translate_errors(driver):
        connection = driver.connect(
            connection_string, autocommit=autocommit, timeout=login_timeout,
        )
        try:
            connection.timeout = timeout
        except driver.Error:
            connection.close()
            raise
    return AzureConnection(connection, driver, as_dict)
