"""Validate the repository's YAML manifest with the supplied schema."""

import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "system.schema.json").read_text(encoding="utf-8"))
    manifest = yaml.safe_load((root / "system.yaml").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(manifest)
    print("system.yaml validates against system.schema.json")
