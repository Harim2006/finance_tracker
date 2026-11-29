"""Roll out tested images to the existing Azure resources from the main workflow."""

from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


ARM = "https://management.azure.com"
API_VERSION = "2025-07-01"
PORTS = {"bills": 5002, "budget": 5001}
WEB_ENDPOINT = "https://hssmallelaieu2024ui.z1.web.core.windows.net"
ASSETS = {
    "config.js": "application/javascript",
    "app.js": "application/javascript",
    "styles.css": "text/css",
    "index.html": "text/html",
}


class DeploymentError(Exception):
    pass


def az(*args, output="json"):
    result = subprocess.run(
        ["az", *args, "--only-show-errors", "--output", output],
        capture_output=True,
        text=True,
        timeout=90,
    )
    if result.returncode:
        raise DeploymentError(f"Azure CLI failed at {' '.join(args[:3])} (exit {result.returncode}).")
    return json.loads(result.stdout) if output == "json" else result.stdout.strip()


def mask(value):
    escaped = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::add-mask::{escaped}", flush=True)


def database_url(prefix, host, service, password):
    encoded = quote(password, safe="")
    return (
        f"mssql://{service}_user:{encoded}@{host}:1433/{prefix}-{service}-db"
        "?encrypt=true&trustservercertificate=false"
    )


def image_name(service, sha):
    return f"ghcr.io/harim2006/finance-{service}:{sha}"


def require_app_settings(app):
    props = app["properties"]
    config = props["configuration"]
    ingress = config["ingress"]
    template = props["template"]
    scale = template["scale"]
    containers = template["containers"]
    if (
        props["workloadProfileName"] != "Consumption"
        or (scale["minReplicas"], scale["maxReplicas"]) != (0, 1)
        or config["activeRevisionsMode"] != "Single"
        or ingress["external"] is not True
        or ingress["allowInsecure"] is not False
        or ingress.get("corsPolicy") is not None
        or config.get("registries")
        or len(containers) != 1
        or containers[0]["resources"]["cpu"] != 0.25
        or containers[0]["resources"]["memory"] != "0.5Gi"
        or {secret["name"] for secret in config.get("secrets") or []} - {"database-url"}
    ):
        raise DeploymentError("Existing Container App settings differ from the approved configuration.")


def rollout_patch(app, service, sha, dsn, ui_origin, bills_url):
    port = PORTS[service]
    container = app["properties"]["template"]["containers"][0]
    env = [
        {"name": "DATABASE_URL", "secretRef": "database-url"},
        {"name": "PORT", "value": str(port)},
        {"name": "GIT_SHA", "value": sha},
        {"name": "UI_ORIGIN", "value": ui_origin},
    ]
    if service == "budget":
        env.append({"name": "BILLS_URL", "value": bills_url})

    probes = [
        {
            "type": probe_type,
            "tcpSocket": {"port": port},
            "periodSeconds": interval,
            "timeoutSeconds": 2,
            "failureThreshold": failures,
        }
        for probe_type, interval, failures in (
            ("Startup", 24, 10), ("Readiness", 5, 3), ("Liveness", 15, 3)
        )
    ]
    return {
        "location": app["location"],
        "properties": {
            "configuration": {
                "ingress": {"targetPort": port},
                "secrets": [{"name": "database-url", "value": dsn}],
            },
            "template": {
                "containers": [{
                    "name": container["name"],
                    "image": image_name(service, sha),
                    "resources": {"cpu": 0.25, "memory": "0.5Gi"},
                    "env": env,
                    "probes": probes,
                }],
            },
        },
    }


def arm_request(resource_id, token, patch=None):
    target = f"{ARM}{resource_id}?api-version={API_VERSION}"
    headers = {"Authorization": f"Bearer {token}"}
    if patch is not None:
        headers["Content-Type"] = "application/json"
    request = Request(
        target, headers=headers,
        data=json.dumps(patch).encode() if patch is not None else None,
        method="PATCH" if patch is not None else "GET",
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response) if patch is None else None
    except HTTPError as error:
        try:
            code = json.loads(error.read(8192))["error"]["code"]
        except (KeyError, TypeError, ValueError, OSError):
            code = ""
        # Only the provider's structured error code is safe to log.
        detail = f" ({code})" if isinstance(code, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,63}", code) else ""
        raise DeploymentError(f"Container Apps {request.method} returned HTTP {error.code}{detail}.") from None
    except (URLError, TimeoutError):
        raise DeploymentError(f"Container Apps {request.method} could not reach Azure.") from None


def read_public(url, origin=None):
    headers = {"Cache-Control": "no-cache"}
    if origin:
        headers["Origin"] = origin
    with urlopen(Request(url, headers=headers), timeout=15) as response:
        if response.status != 200:
            raise DeploymentError("Public verification expected HTTP 200.")
        return response.read(), response.headers


def healthy(url, sha, origin):
    try:
        body, headers = read_public(f"{url}/health", origin)
        health = json.loads(body)
    except (OSError, HTTPException, ValueError, DeploymentError):
        return False
    return (
        health == {"status": "ok", "db": "ok", "version": sha}
        and headers.get("Access-Control-Allow-Origin") == origin
    )


def verify_apps(apps, urls, token, sha, origin):
    pending = set(PORTS)
    deadline = time.monotonic() + 480
    while pending and time.monotonic() < deadline:
        for service in sorted(pending):
            if not healthy(urls[service], sha, origin):
                continue
            app = arm_request(apps[service]["id"], token)
            require_app_settings(app)
            props = app["properties"]
            # Express assigns the revision name and can reuse its --latest name.
            revision = props.get("latestRevisionName")
            if not revision:
                continue
            state = arm_request(f"{app['id']}/revisions/{revision}", token)["properties"]
            # Scale-to-zero revisions can omit the app's latestReadyRevisionName.
            if (
                not state["active"]
                or state["trafficWeight"] != 100
                or state["provisioningState"] != "Provisioned"
                or state["template"]["containers"][0]["image"] != image_name(service, sha)
            ):
                continue
            ingress = props["configuration"]["ingress"]
            container = props["template"]["containers"][0]
            if (
                ingress["targetPort"] != PORTS[service]
                or container["image"] != image_name(service, sha)
                or {"name": "DATABASE_URL", "secretRef": "database-url"} not in container["env"]
            ):
                raise DeploymentError(f"{service} revision does not match the requested deployment.")
            print(f"{service}: {revision} serves {image_name(service, sha)} at {urls[service]}/health")
            pending.remove(service)
        if pending:
            time.sleep(10)
    if pending:
        raise DeploymentError(f"No healthy revision with the expected SHA and CORS for {', '.join(sorted(pending))}.")


def publish_ui(storage, origin, urls, sha):
    ui = Path(__file__).resolve().parents[1] / "ui"
    assets = {name: (ui / name).read_bytes() for name in ASSETS if name != "config.js"}
    config = {"budgetUrl": urls["budget"], "billsUrl": urls["bills"]}
    assets["config.js"] = f"window.FINANCE_API_CONFIG = {json.dumps(config)};\n".encode()
    storage_args = ("--account-name", storage, "--container-name", "$web", "--auth-mode", "login")

    with tempfile.TemporaryDirectory() as directory:
        for name, content_type in ASSETS.items():
            asset = Path(directory, name)
            asset.write_bytes(assets[name])
            az(
                "storage", "blob", "upload", *storage_args, "--name", name, "--file", str(asset),
                "--content-type", content_type, "--content-cache-control", "no-cache",
                "--overwrite", "true", output="none",
            )

    def blob_names():
        return set(az("storage", "blob", "list", *storage_args, "--num-results", "*", "--query", "[].name"))

    for name in sorted(blob_names() - ASSETS.keys()):
        az("storage", "blob", "delete", *storage_args, "--name", name, output="none")
    if blob_names() != ASSETS.keys():
        raise DeploymentError("Static website inventory does not match the public asset allowlist.")
    for name, content in assets.items():
        path = "" if name == "index.html" else name
        body, _ = read_public(f"{origin}/{path}?v={sha}")
        if body != content:
            raise DeploymentError(f"Static website returned outdated content for {name}.")
    print(f"Verified the four public assets at {origin}/")


def deploy():
    sha = os.environ["GITHUB_SHA"]
    prefix, group, storage = (os.environ[key] for key in ("PREFIX", "RESOURCE_GROUP", "UI_STORAGE"))
    passwords = {service: os.environ.pop(f"{service.upper()}_DB_PASSWORD") for service in PORTS}
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise DeploymentError("Invalid GitHub commit identifier.")
    if not all((prefix, group, storage, *passwords.values())):
        raise DeploymentError("Missing Azure repository variables or database secrets.")

    origin = az("storage", "account", "show", "-g", group, "-n", storage,
                "--query", "primaryEndpoints.web", output="tsv").rstrip("/")
    host = az("sql", "server", "show", "-g", group, "-n", f"{prefix}-sql",
              "--query", "fullyQualifiedDomainName", output="tsv")
    if origin != WEB_ENDPOINT or host != f"{prefix}-sql.database.windows.net":
        raise DeploymentError("Unexpected Azure Static Website origin or SQL server hostname.")

    subscription = az("account", "show", "--query", "id", output="tsv")
    token = az("account", "get-access-token", "--resource", f"{ARM}/",
               "--query", "accessToken", output="tsv")
    apps, urls, patches = {}, {}, {}
    for service in PORTS:
        resource_id = (
            f"/subscriptions/{subscription}/resourceGroups/{quote(group, safe='')}"
            f"/providers/Microsoft.App/containerApps/{quote(f'{prefix}-{service}', safe='')}"
        )
        app = apps[service] = arm_request(resource_id, token)
        require_app_settings(app)
        fqdn = app["properties"]["configuration"]["ingress"]["fqdn"]
        if not re.fullmatch(rf"{re.escape(prefix)}-{service}\.[a-z0-9.-]+\.azurecontainerapps\.io", fqdn):
            raise DeploymentError(f"Unexpected {service} ingress hostname.")
        urls[service] = f"https://{fqdn}"
        dsn = database_url(prefix, host, service, passwords[service])
        mask(quote(passwords[service], safe=""))
        mask(dsn)
        patches[service] = rollout_patch(app, service, sha, dsn, origin, urls["bills"])

    for service, app in apps.items():
        print(f"Requesting {service} rollout for {sha}", flush=True)
        arm_request(app["id"], token, patches[service])
    verify_apps(apps, urls, token, sha, origin)
    publish_ui(storage, origin, urls, sha)


if __name__ == "__main__":
    try:
        deploy()
    except DeploymentError as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        # Azure exceptions and response bodies can contain request details.
        raise SystemExit(f"Deployment stopped ({type(error).__name__}).") from None
