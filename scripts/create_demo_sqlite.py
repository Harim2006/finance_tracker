"""Create or reopen a local SQLite file with Assignment 1's demo seed."""

import argparse
from pathlib import Path

from flask import Flask

from database import close_db, init_db, seed_sample_data


def create_demo(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        # Reserve the filename without opening an existing financial database.
        with path.open("xb"):
            pass
    except FileExistsError:
        return False

    app = Flask(__name__)
    app.config["DATABASE"] = str(path)
    app.teardown_appcontext(close_db)
    try:
        with app.app_context():
            init_db()
            seed_sample_data()
    except Exception:
        path.unlink()
        raise
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Local SQLite file dedicated to demo seed data.")
    if create_demo(parser.parse_args().path):
        print("Assignment 1 demo SQLite data is ready.")
    else:
        print("The existing SQLite file was left unchanged.")
