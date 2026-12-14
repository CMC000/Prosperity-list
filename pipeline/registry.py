"""Load and validate the hand-curated registry of companies and founders."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import yaml

from . import config


class RegistryError(ValueError):
    pass


def _check_references(entry: dict) -> list[str]:
    problems = []
    names = {f["name"] for f in entry["founders"]}
    if entry["status"] == "public":
        keys = {c["key"] for c in entry["classes"]}
        for cls in entry["classes"]:
            if not cls.get("ticker") and not cls.get("priced_as"):
                problems.append(f"class {cls['key']} needs a ticker or priced_as")
            if cls.get("priced_as") and cls["priced_as"] not in keys:
                problems.append(f"class {cls['key']} priced_as unknown class {cls['priced_as']}")
        for item in entry.get("holdings_baseline", []) + entry.get("shares_override", []) + entry.get("shares_adjustments", []):
            if item["class"] not in keys:
                problems.append(f"unknown class {item['class']}")
        for item in entry.get("holdings_baseline", []):
            if item["founder"] not in names:
                problems.append(f"baseline for unknown founder {item['founder']}")
    else:
        for item in entry.get("founder_stakes", []):
            if item["founder"] not in names:
                problems.append(f"stake for unknown founder {item['founder']}")
        if sum(s["fraction"] for s in entry.get("founder_stakes", [])) > 1:
            problems.append("founder stakes add up to more than 100%")
    return problems


def load(directory: Path = config.REGISTRY_DIR) -> list[dict]:
    schema = json.loads(config.SCHEMA_PATH.read_text())
    entries, errors, slugs = [], [], set()
    for path in sorted(directory.glob("*.yaml")):
        entry = yaml.safe_load(path.read_text())
        try:
            jsonschema.validate(entry, schema)
        except jsonschema.ValidationError as exc:
            errors.append(f"{path.name}: {exc.message} at {list(exc.absolute_path)}")
            continue
        if entry["slug"] != path.stem:
            errors.append(f"{path.name}: slug must match file name")
        if entry["slug"] in slugs:
            errors.append(f"{path.name}: duplicate slug")
        slugs.add(entry["slug"])
        errors += [f"{path.name}: {p}" for p in _check_references(entry)]
        entries.append(entry)
    if errors:
        raise RegistryError("\n".join(errors))
    return entries


if __name__ == "__main__":
    print(f"{len(load())} registry entries valid")
