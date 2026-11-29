"""Test the deployment payload and public verification without contacting Azure."""

from io import BytesIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, unquote, urlsplit
from urllib.error import HTTPError

from scripts import deploy_azure as cd


class AzureDeploymentTests(unittest.TestCase):
    def test_azure_error_reports_code_without_logging_response_body(self):
        body = b'{"error":{"code":"ExpressRevisionSuffixNotSupported","message":"synthetic sensitive detail"}}'
        problem = HTTPError("https://management.azure.com/example", 400, "Bad Request", {}, BytesIO(body))
        with patch.object(cd, "urlopen", side_effect=problem):
            with self.assertRaises(cd.DeploymentError) as error:
                cd.arm_request("/apps/bills", "test-token", {"example": True})
        self.assertEqual(str(error.exception), "Container Apps PATCH returned HTTP 400 (ExpressRevisionSuffixNotSupported).")

    def test_database_urls_encode_passwords_and_keep_databases_separate(self):
        host = "demo-sql.database.windows.net"
        password = "a:@/?#[]%!+ ü"
        for service in cd.PORTS:
            with self.subTest(service=service):
                parsed = urlsplit(cd.database_url("demo", host, service, password))
                self.assertEqual(parsed.scheme, "mssql")
                self.assertEqual(parsed.username, f"{service}_user")
                self.assertEqual(unquote(parsed.password), password)
                self.assertNotIn(password, parsed.geturl())
                self.assertEqual((parsed.hostname, parsed.port), (host, 1433))
                self.assertEqual(parsed.path, f"/demo-{service}-db")
                self.assertEqual(parse_qs(parsed.query), {
                    "encrypt": ["true"], "trustservercertificate": ["false"],
                })

    def test_rollout_targets_ports_and_keeps_database_access_out_of_probes(self):
        app = {"location": "austriaeast", "properties": {"template": {"containers": [{"name": "api"}]}}}
        sha = "a" * 40
        for service, port in cd.PORTS.items():
            with self.subTest(service=service):
                result = cd.rollout_patch(
                    app, service, sha, "synthetic-dsn", cd.WEB_ENDPOINT, "https://bills.example",
                )["properties"]
                self.assertEqual(result["configuration"]["ingress"]["targetPort"], port)
                self.assertNotIn("corsPolicy", result["configuration"]["ingress"])
                self.assertNotIn("scale", result["template"])
                self.assertNotIn("revisionSuffix", result["template"])
                self.assertEqual(result["configuration"]["secrets"], [
                    {"name": "database-url", "value": "synthetic-dsn"},
                ])
                container = result["template"]["containers"][0]
                self.assertEqual(container["image"], cd.image_name(service, sha))
                self.assertEqual(container["resources"], {"cpu": 0.25, "memory": "0.5Gi"})
                self.assertNotIn("synthetic-dsn", json.dumps(container))
                env = {entry["name"]: entry for entry in container["env"]}
                self.assertEqual(env["DATABASE_URL"]["secretRef"], "database-url")
                self.assertEqual(env["UI_ORIGIN"]["value"], cd.WEB_ENDPOINT)
                self.assertEqual("BILLS_URL" in env, service == "budget")
                self.assertEqual({probe["type"] for probe in container["probes"]}, {
                    "Startup", "Readiness", "Liveness",
                })
                for probe in container["probes"]:
                    self.assertEqual(probe["tcpSocket"], {"port": port})
                    self.assertNotIn("httpGet", probe)
                    self.assertLessEqual(probe["failureThreshold"], 10)
                    if probe["type"] == "Startup":
                        self.assertEqual(probe["periodSeconds"] * probe["failureThreshold"], 240)

    def test_health_requires_current_sha_and_exact_cors(self):
        for version, origin, expected in (
            ("current", cd.WEB_ENDPOINT, True),
            ("previous", cd.WEB_ENDPOINT, False),
            ("current", "*", False),
        ):
            body = json.dumps({"status": "ok", "db": "ok", "version": version}).encode()
            with patch.object(cd, "read_public", return_value=(body, {"Access-Control-Allow-Origin": origin})):
                self.assertEqual(cd.healthy("https://app.example", "current", cd.WEB_ENDPOINT), expected)

    def test_healthy_old_replica_does_not_count_as_successful_rollout(self):
        apps = {
            service: {
                "id": f"/apps/{service}", "name": service,
                "properties": {"latestRevisionName": f"{service}--latest"},
            }
            for service in cd.PORTS
        }
        urls = {service: f"https://{service}.example" for service in cd.PORTS}

        def arm_read(path, token):
            if "/revisions/" in path:
                return {"properties": {
                    "active": True, "trafficWeight": 100, "provisioningState": "Provisioned",
                    "template": {"containers": [{"image": cd.image_name("bills", "b" * 40)}]},
                }}
            return apps[path.rsplit("/", 1)[-1]]

        with (
            patch.object(cd, "arm_request", side_effect=arm_read),
            patch.object(cd, "healthy", return_value=True),
            patch.object(cd, "require_app_settings"),
            patch.object(cd.time, "monotonic", side_effect=[0, 1, 481]),
            patch.object(cd.time, "sleep"),
        ):
            with self.assertRaisesRegex(cd.DeploymentError, "bills, budget"):
                cd.verify_apps(apps, urls, "test-token", "a" * 40, cd.WEB_ENDPOINT)

    def test_static_upload_uses_environments_urls_and_only_public_assets(self):
        published = {"obsolete.css": b"old"}
        urls = {"budget": "https://budget.example", "bills": "https://bills.example"}

        def storage_cli(*args, **kwargs):
            self.assertEqual(args[:2], ("storage", "blob"))
            self.assertEqual(args[args.index("--container-name") + 1], "$web")
            self.assertEqual(args[args.index("--auth-mode") + 1], "login")
            if args[2] == "list":
                return list(published)
            name = args[args.index("--name") + 1]
            if args[2] == "upload":
                published[name] = Path(args[args.index("--file") + 1]).read_bytes()
            elif args[2] == "delete":
                del published[name]
            else:
                self.fail("Unexpected storage operation")

        def fetch(url):
            return published[urlsplit(url).path.lstrip("/") or "index.html"], {}

        with patch.object(cd, "az", side_effect=storage_cli), patch.object(cd, "read_public", side_effect=fetch):
            cd.publish_ui("public-assets", cd.WEB_ENDPOINT, urls, "current")

        self.assertEqual(set(published), {"index.html", "styles.css", "app.js", "config.js"})
        config = published["config.js"].decode().split(" = ", 1)[1].rstrip(";\n")
        self.assertEqual(json.loads(config), {"budgetUrl": urls["budget"], "billsUrl": urls["bills"]})
