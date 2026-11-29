"""Build the local images and exercise Budget's real HTTP dependency on Bills."""

from contextlib import closing
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.request import Request, urlopen

if __package__:
    from .configure_compose_urls import encoded_passwords
else:
    from configure_compose_urls import encoded_passwords


ROOT = Path(__file__).resolve().parents[1]
COMPOSE_OVERRIDE = """\
services:
  sqlserver:
    ports: !reset []
    volumes: !override
      - type: tmpfs
        target: /var/opt/mssql
        tmpfs:
          mode: 1023
  db-init:
    image: !reset null
  budget:
    image: !reset null
    ports: !reset []
  bills:
    image: !reset null
    ports: !reset []
  ui:
    ports: !override
      - target: 80
        host_ip: 127.0.0.1
volumes: !reset {}
"""


def request_json(origin, path, expected_status=200, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(origin + path, data=data, headers={"Content-Type": "application/json"})
    try:
        response = urlopen(request, timeout=15)
    except HTTPError as error:
        response = error
    with response:
        if response.status != expected_status:
            raise RuntimeError(f"{request.get_method()} {path}: expected {expected_status}, got {response.status}")
        return json.load(response)


def check_cross_service(compose, origin):
    with urlopen(origin, timeout=10) as response:
        if b"Personal Finance Tracker" not in response.read():
            raise RuntimeError("Stock Nginx did not serve the app")
    with urlopen(origin + "/config.js", timeout=10) as response:
        config = response.read()
        if b"/api/budget" not in config or b"/api/bills" not in config:
            raise RuntimeError("Stock Nginx did not serve the same-origin config")
    for service in ("budget", "bills"):
        health = request_json(origin, f"/api/{service}/health")
        if health["db"] != "ok":
            raise RuntimeError(f"{service} did not confirm its database health")

    summary_path = "/api/budget/api/dashboard/summary"
    before = request_json(origin, summary_path)
    bill = {"name": "CI weekly bill", "amount": 32.5, "frequency": "weekly", "due_day": 1}
    request_json(origin, "/api/bills/bills/create", 201, bill)
    after = request_json(origin, summary_path)
    if after["upcoming_bills_30days"] != before["upcoming_bills_30days"] + bill["amount"]:
        raise RuntimeError("Budget's dashboard did not include the bill just written through Bills")

    compose("stop", "bills")
    unavailable = request_json(origin, summary_path, 503)
    if unavailable.get("error") != "Bills service unavailable; try again later":
        raise RuntimeError("Budget did not return its documented dependency error")
    request_json(origin, "/api/budget/health")
    request_json(origin, "/api/budget/envelopes/create", 201, {
        "name": "CI envelope", "monthly_allocation": 100, "overspend_rule": "stop",
    })

    # Keep the same Nginx instance while replacing both API containers.
    ui_id = compose("ps", "-q", "ui", capture_output=True).stdout
    compose("up", "--no-deps", "--no-build", "--force-recreate", "--wait",
            "--wait-timeout", "90", "budget", "bills")
    deadline = monotonic() + 20
    while True:
        try:
            restored = request_json(origin, summary_path)
            break
        except (RuntimeError, OSError):
            if monotonic() >= deadline:
                raise
            sleep(1)
    if restored["upcoming_bills_30days"] != after["upcoming_bills_30days"]:
        raise RuntimeError("Budget did not recover its persisted Bills total")
    if compose("ps", "-q", "ui", capture_output=True).stdout != ui_id:
        raise RuntimeError("Nginx restarted during the backend replacement test")
    request_json(origin, "/api/bills/health")
    print("Stock Nginx served both APIs through backend recreation. Cross-service and partial-failure checks passed.")


def check_sqlite_import(compose, origin, fixture):
    def run_import(*options, check=True):
        return compose(
            "run", "--rm", "--no-deps", "-v", f"{fixture}:/import/source.sqlite:ro",
            "db-init", "python", "db/import_sqlite.py", "/import/source.sqlite", *options,
            capture_output=True, check=check,
        )

    def snapshot():
        return (
            request_json(origin, "/api/budget/envelopes"),
            request_json(origin, "/api/budget/transactions?days=3650"),
            request_json(origin, "/api/bills/bills"),
            request_json(origin, "/api/bills/bills/701/history"),
        )

    before = snapshot_without_history(origin)
    preview = run_import("--dry-run").stdout
    if preview.count("would insert 1") != 6 or snapshot_without_history(origin) != before:
        raise RuntimeError("SQLite preview did not plan six rows without writes")
    if run_import().stdout.count("inserted 1") != 6:
        raise RuntimeError("SQLite import did not preserve all six table rows")
    imported = snapshot()
    envelope = next(row for row in imported[0] if row["id"] == 701)
    expense = next(row for row in imported[1] if row["envelope_id"] == 701)
    bill = next(row for row in imported[2] if row["id"] == 701)
    payment = imported[3][0]
    if (envelope["current_balance"], expense["amount"], bill["due_day"],
            payment["status"], payment["amount_paid"]) != (52.65, 7.35, 365, "paid", 22.50):
        raise RuntimeError("Imported balances, identifiers or payment history differ")
    if run_import().stdout.count("inserted 0, identical 1") != 6 or snapshot() != imported:
        raise RuntimeError("SQLite re-import was not idempotent")

    with closing(sqlite3.connect(fixture)) as source, source:
        source.execute("INSERT INTO envelopes SELECT 702, 'Rollback probe', monthly_allocation, current_balance, "
                       "overspend_rule, rollover_enabled, created_at, last_rollover_date FROM envelopes WHERE id = 701")
        source.execute("INSERT INTO bills SELECT 702, 'Rollback probe', amount, frequency, 500, category, auto_pay, "
                       "next_due_date, created_at, active FROM bills WHERE id = 701")
    if run_import(check=False).returncode == 0 or snapshot() != imported:
        raise RuntimeError("Invalid Bills import did not roll back both databases")
    with closing(sqlite3.connect(fixture)) as source, source:
        source.execute("DELETE FROM bills WHERE id = 702")
        source.execute("UPDATE bills SET amount = 21 WHERE id = 701")
    conflict = run_import(check=False)
    if conflict.returncode == 0 or "Conflicting existing row" not in conflict.stdout + conflict.stderr:
        raise RuntimeError("The importer accepted conflicting existing rows")
    if snapshot() != imported:
        raise RuntimeError("Conflict checking changed imported data")
    envelope = request_json(origin, "/api/budget/envelopes/create", 201, {
        "name": "After SQLite import", "monthly_allocation": 100,
    })
    bill = request_json(origin, "/api/bills/bills/create", 201, {
        "name": "After SQLite import", "amount": 15, "frequency": "monthly", "due_day": 12,
    })
    if envelope["id"] <= 701 or bill["id"] <= 701:
        raise RuntimeError("New records did not advance beyond the imported identity")
    print("SQLite import passed: dry-run, parent keys, amounts, payment history, idempotency, conflict and rollback.")


def snapshot_without_history(origin):
    return request_json(origin, "/api/budget/envelopes"), request_json(origin, "/api/bills/bills")


def main():
    passwords = {
        name: "Aa1!:@/?#+%$'[]" + secrets.token_hex(16)
        for name in ("MSSQL_SA_PASSWORD", "BUDGET_DB_PASSWORD", "BILLS_DB_PASSWORD")
    }
    encoded = encoded_passwords(passwords)
    env = {**os.environ, **passwords, **encoded}
    project = "finance-ci-" + secrets.token_hex(5)
    with TemporaryDirectory(prefix="finance-compose-") as directory:
        scratch = Path(directory)
        env_file = scratch / "empty.env"
        env_file.touch()
        override = scratch / "compose.ci.yml"
        override.write_text(COMPOSE_OVERRIDE, encoding="utf-8")
        base = ["docker", "compose", "--project-name", project, "--env-file", str(env_file),
                "-f", str(ROOT / "docker-compose.yml")]
        isolated = [*base, "-f", str(override)]

        def compose(*args, capture_output=False, check=True):
            return subprocess.run(
                [*isolated, *args], cwd=ROOT, env=env, check=check,
                text=True, capture_output=capture_output,
            )

        subprocess.run([*base, "config", "--quiet"], cwd=ROOT, env=env, check=True)
        compose("config", "--quiet")
        try:
            compose("build")
            compose("up", "--no-build", "--wait", "--wait-timeout", "240")
            address = compose("port", "ui", "80", capture_output=True).stdout.strip()
            origin = "http://" + address
            check_cross_service(compose, origin)
            fixture = scratch / "source.sqlite"
            with closing(sqlite3.connect(fixture)) as source, source:
                source.executescript((ROOT / "scripts/sqlite_import_fixture.sql").read_text(encoding="utf-8"))
            check_sqlite_import(compose, origin, fixture)
            compose("run", "--rm", "--no-deps", "db-init")
        except Exception:
            logs = compose("logs", "--no-color", "--tail", "60", capture_output=True, check=False)
            output = logs.stdout + logs.stderr
            for password in (*passwords.values(), *encoded.values()):
                output = output.replace(password, "[redacted]")
            print(output)
            raise
        finally:
            compose("down", "--rmi", "local")


if __name__ == "__main__":
    main()
