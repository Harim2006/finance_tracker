"""Run one service's migrations before starting its HTTP process."""

import os
from pathlib import Path
import sys

from migrate import run_migrations
from sql_connection import FREETDS_CONFIG, parse_database_url


def migrate_before_start(config, database_url):
    # A paused Azure SQL database can return transient errors while it resumes.
    use_startup_retries = (
        config["server"].endswith(".database.windows.net")
        and "DB_CONNECT_ATTEMPTS" not in os.environ
    )
    if use_startup_retries:
        os.environ["DB_CONNECT_ATTEMPTS"] = "9"
    try:
        run_migrations(config["database"], Path("migrations"), database_url)
    finally:
        if use_startup_retries:
            os.environ.pop("DB_CONNECT_ATTEMPTS")


def start_service(command):
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        config = parse_database_url(database_url)
        if config.get("encryption") == "require":
            os.environ["FREETDSCONF"] = str(FREETDS_CONFIG)
        migrate_before_start(config, database_url)
    os.execvp(command[0], command)


if __name__ == "__main__":
    start_service(sys.argv[1:])
