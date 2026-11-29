"""Build the local images and exercise Budget's real HTTP dependency on Bills."""

import json
import os
from pathlib import Path
import secrets
import subprocess
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request, urlopen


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
    image: !reset null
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
    print("Compose integration passed: live Bills data reached Budget, and Budget stayed available during a Bills outage.")


def main():
    passwords = {
        name: "Aa1!" + secrets.token_hex(16)
        for name in ("MSSQL_SA_PASSWORD", "BUDGET_DB_PASSWORD", "BILLS_DB_PASSWORD")
    }
    env = {**os.environ, **passwords}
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
            check_cross_service(compose, "http://" + address)
        except Exception:
            logs = compose("logs", "--no-color", "--tail", "60", capture_output=True, check=False)
            output = logs.stdout + logs.stderr
            for password in passwords.values():
                output = output.replace(password, "[redacted]")
            print(output)
            raise
        finally:
            compose("down", "--rmi", "local")


if __name__ == "__main__":
    main()
