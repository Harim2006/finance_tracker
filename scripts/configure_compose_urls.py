"""Synchronize the percent-encoded Compose password components in an ignored .env."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote


SQL_SERVICES = ("BUDGET", "BILLS")


def encoded_passwords(settings):
    encoded = {}
    for service in SQL_SERVICES:
        password = settings.get(f"{service}_DB_PASSWORD")
        if not password:
            raise ValueError(f"Set {service}_DB_PASSWORD before generating local SQL URLs.")
        encoded[f"{service}_DB_URL_PASSWORD"] = quote(password, safe="")
    return encoded


def configure(path):
    from dotenv import dotenv_values

    # Match Compose's environment override precedence for the raw passwords.
    values = encoded_passwords({**dotenv_values(path, interpolate=False), **os.environ})
    lines = path.read_text(encoding="utf-8").splitlines()
    lines = [
        line for line in lines
        if line.partition("=")[0].strip().removeprefix("export ").strip() not in values
    ]
    lines.extend(f"{key}={value}" for key, value in values.items())
    with NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=path.parent,
                            prefix=".env.", delete=False) as output:
        temporary = Path(output.name)
        output.write("\n".join(lines) + "\n")
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        configure(Path(".env"))
    except (OSError, ValueError) as error:
        raise SystemExit(f"Could not prepare local SQL URL settings ({type(error).__name__}).") from None
    print("Local SQL URL settings updated in .env.")
