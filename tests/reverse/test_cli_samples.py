import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLE_FILE = ROOT / "tests" / "reverse" / "samples" / "cli-profiles.json"
SCHEMA_FILE = ROOT / "tests" / "reverse" / "schemas" / "cli-profiles.schema.json"


def _matches_type(value, expected):
    if isinstance(expected, list):
        return any(_matches_type(value, item) for item in expected)
    return {
        "object": lambda: isinstance(value, dict),
        "array": lambda: isinstance(value, list),
        "string": lambda: isinstance(value, str),
        "integer": lambda: isinstance(value, int) and not isinstance(value, bool),
        "number": lambda: isinstance(value, (int, float)) and not isinstance(value, bool),
        "boolean": lambda: isinstance(value, bool),
        "null": lambda: value is None,
    }[expected]()


def _validate(value, schema, path="$"):
    errors = []
    expected = schema.get("type")
    if expected and not _matches_type(value, expected):
        return [f"{path}: expected {expected}"]
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: expected constant {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value is outside enum")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing required property {key}")
        for key, child in schema.get("properties", {}).items():
            if key in value:
                errors.extend(_validate(value[key], child, f"{path}.{key}"))
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: fewer than minItems")
        child = schema.get("items")
        if child:
            for index, item in enumerate(value):
                errors.extend(_validate(item, child, f"{path}[{index}]"))
    return errors


def _load():
    return (
        json.loads(SAMPLE_FILE.read_text(encoding="utf-8")),
        json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))["$defs"],
    )


def test_cli_profile_samples_match_their_schemas():
    samples, schemas = _load()
    assert set(samples) == set(schemas)
    for name, sample in samples.items():
        assert not _validate(sample, schemas[name]), name


def test_cli_profile_schemas_reject_missing_required_fields():
    samples, schemas = _load()
    for name, sample in samples.items():
        broken = copy.deepcopy(sample)
        schema = schemas[name]
        if isinstance(broken, list):
            broken[0].pop(schema["items"]["required"][0], None)
        else:
            broken.pop(schema["required"][0], None)
        assert _validate(broken, schema), name


def test_cli_profile_schemas_reject_wrong_field_types():
    samples, schemas = _load()
    for name in ("health", "source_inventory", "dependencies", "binary_header",
                 "bench_cli", "validate_golden", "compare_runs"):
        broken = copy.deepcopy(samples[name])
        broken[schemas[name]["required"][0]] = []
        assert _validate(broken, schemas[name]), name
