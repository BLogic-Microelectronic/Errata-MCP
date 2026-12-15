"""JSON Schema loading and validation for mcu-errata-mcp data files."""

from __future__ import annotations

import json
from functools import lru_cache
import importlib.util
from pathlib import Path
from typing import Any, Literal

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from .errors import ValidationProblem

SCHEMA_VERSION = "0.4"

# Versions a data file may declare. 0.2 only adds optional fields, 0.3 only
# adds reference-only records and 0.4 only lets a source date be month-only or
# null, so older files are still read with the current schema. A file with
# reference-only records must declare 0.3 or later; a file whose sources carry
# a month-only date or no date must declare 0.4.
SUPPORTED_SCHEMA_VERSIONS: tuple[str, ...] = ("0.1", "0.2", "0.3", "0.4")

FileKind = Literal["errata", "revision_map"]

_SCHEMA_FILES: dict[str, str] = {
    "common": "common.schema.json",
    "errata": "errata.schema.json",
    "revision_map": "revision_map.schema.json",
}


def schema_dir() -> Path:
    """Directory holding the JSON Schema files (repo checkout or installed package)."""
    return package_dir("mcu_errata_mcp._schema")


def package_dir(package: str) -> Path:
    """Filesystem directory of a data-only package (works for editable and wheel installs)."""
    spec = importlib.util.find_spec(package)
    if spec is None or not spec.submodule_search_locations:
        raise FileNotFoundError(f"package {package!r} not found; is mcu-errata-mcp installed?")
    return Path(list(spec.submodule_search_locations)[0])


def load_schema(name: str) -> dict[str, Any]:
    """Return one schema document by short name: 'common', 'errata' or 'revision_map'."""
    return json.loads((schema_dir() / _SCHEMA_FILES[name]).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def _validator(kind: FileKind) -> Draft202012Validator:
    resources_ = []
    for name in _SCHEMA_FILES:
        doc = load_schema(name)
        resource = Resource.from_contents(doc)
        resources_.append((doc["$id"], resource))
    registry: Registry = Registry().with_resources(resources_)
    schema = load_schema(kind)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, registry=registry, format_checker=FormatChecker())


def check_schemas() -> list[str]:
    """Check that the schema files are valid JSON Schema and agree on the version."""
    from jsonschema.exceptions import SchemaError

    problems = []
    for name, filename in _SCHEMA_FILES.items():
        try:
            doc = load_schema(name)
            Draft202012Validator.check_schema(doc)
        except (OSError, ValueError, SchemaError) as exc:
            problems.append(f"{filename}: {exc}")
            continue
        if f"/schema/v{SCHEMA_VERSION}/" not in doc.get("$id", ""):
            problems.append(f"{filename}: $id does not name schema v{SCHEMA_VERSION}")
    common = load_schema("common") if not problems else {}
    if common and tuple(common["$defs"]["schema_version"].get("enum", ())) != SUPPORTED_SCHEMA_VERSIONS:
        problems.append(
            f"common.schema.json: schema_version enum is not {list(SUPPORTED_SCHEMA_VERSIONS)}"
        )
    problems.extend(_check_vocabulary_file())
    return problems


def _check_vocabulary_file() -> list[str]:
    import yaml

    from .vocabulary import PERIPHERALS_FILE, check_vocabulary

    try:
        raw = yaml.safe_load((schema_dir() / PERIPHERALS_FILE).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return [f"{PERIPHERALS_FILE}: {exc}"]
    return [f"{PERIPHERALS_FILE}: {p}" for p in check_vocabulary(raw)]


def validate_document(doc: Any, file: Path) -> list[ValidationProblem]:
    """Validate one parsed YAML document against the schema its ``kind`` names.

    Returns an empty list when the document is valid.
    """
    if not isinstance(doc, dict):
        return [ValidationProblem(file, "", "top level must be a mapping")]
    kind = doc.get("kind")
    if kind not in ("errata", "revision_map"):
        return [
            ValidationProblem(file, "/kind", "must be 'errata' or 'revision_map'")
        ]
    errors = sorted(_validator(kind).iter_errors(doc), key=lambda e: list(e.absolute_path))
    return [
        ValidationProblem(file, _pointer(e.absolute_path), e.message) for e in errors
    ]


def _pointer(path: Any) -> str:
    return "".join(f"/{p}" for p in path)
