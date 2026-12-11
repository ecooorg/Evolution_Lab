import pytest
from pydantic import ValidationError

from aether.storage.schemas import Evidence, Observation, Profile


def observation_payload():
    return {
        "id": "obs_0123456789abcdef",
        "run_id": "run_2026-12-08T03:00:00Z_0123456",
        "profile": "source_inventory",
        "command": "source",
        "args": ["tests/aether/corpus/mini-project"],
        "target": "tests/aether/corpus/mini-project",
        "target_hash": "sha256:" + "a" * 64,
        "repo_sha": "a" * 40,
        "reverse_version": "2.0.63",
        "host": {
            "os": "linux",
            "arch": "x64",
            "node": "22.23.5",
            "host_class": "gh-ubuntu-latest",
            "cpus": 4,
        },
        "started_at": "2026-12-08T03:00:12Z",
        "duration_ms": 412,
        "status": "completed",
        "exit_code": 0,
        "payload_digest": "sha256:" + "b" * 64,
        "summary": {"files": 12, "imports": 31},
        "coverage": {"files_seen": 12, "files_skipped": 0},
        "limitations": ["textual imports only"],
        "artifact_ref": "actions-artifact://1234/grounding",
    }


def test_observation_round_trips_and_rejects_invalid_ranges():
    observation = Observation.model_validate(observation_payload())
    restored = Observation.model_validate_json(observation.model_dump_json())

    assert restored == observation
    assert restored.host.host_class == "gh-ubuntu-latest"
    assert restored.summary["files"] == 12

    invalid = observation_payload()
    invalid["duration_ms"] = -1
    with pytest.raises(ValidationError):
        Observation.model_validate(invalid)

    invalid = observation_payload()
    invalid["repo_sha"] = "not-a-commit"
    with pytest.raises(ValidationError):
        Observation.model_validate(invalid)


def test_evidence_round_trips_with_explicit_class_alias_and_quality_bounds():
    payload = {
        "id": "ev_0123456789abcdef",
        "observation_id": "obs_0123456789abcdef",
        "class": "E2",
        "method": "reverse-profile@1",
        "input_hash": "sha256:" + "c" * 64,
        "quality": 0.75,
        "session_id": "session-1",
        "created_at": "2026-12-08T03:01:00Z",
    }
    evidence = Evidence.model_validate(payload)
    restored = Evidence.model_validate_json(evidence.model_dump_json(by_alias=True))

    assert restored == evidence
    assert restored.evidence_class == "E2"
    assert restored.model_dump(by_alias=True)["class"] == "E2"

    invalid = dict(payload, quality=1.01)
    with pytest.raises(ValidationError):
        Evidence.model_validate(invalid)

    invalid = dict(payload, **{"class": "E9"})
    with pytest.raises(ValidationError):
        Evidence.model_validate(invalid)


def test_profile_is_a_bounded_static_allowlist_entry():
    profile = Profile.model_validate({
        "name": "bench_cli",
        "command": "benchmark",
        "fixed_args": ["--command", "node"],
        "mode": "controlled-exec",
        "target_scope": "corpus",
        "expected_schema": "benchmark.result.v1",
        "timeout_seconds": 30,
        "max_output_bytes": 1_048_576,
        "schema_version": 1,
        "description": "Run a fixed benchmark script from the corpus.",
    })
    assert Profile.model_validate_json(profile.model_dump_json()) == profile

    invalid = profile.model_dump()
    invalid["timeout_seconds"] = 121
    with pytest.raises(ValidationError):
        Profile.model_validate(invalid)

    invalid = profile.model_dump()
    invalid["mode"] = "arbitrary-command"
    with pytest.raises(ValidationError):
        Profile.model_validate(invalid)


def test_graph_v2_node_types_and_provenance_fields_are_backward_compatible():
    from aether.storage.schemas import Node

    legacy = Node.model_validate({
        "id": "module:src/legacy.ts",
        "type": "module",
        "name": "legacy.ts",
        "sti": 0.25,
        "updated_at": "2026-12-08T03:00:00Z",
    })
    assert legacy.origin == "hypothesis"
    assert legacy.status == "active"
    assert legacy.evidence_ids == []
    assert legacy.content_hash is None

    node = Node.model_validate({
        "id": "test:tests/aether/test_grounding_schemas.py",
        "type": "test",
        "name": "test_grounding_schemas.py",
        "path": "tests/aether/test_grounding_schemas.py",
        "content_hash": "sha256:" + "a" * 64,
        "origin": "structural",
        "status": "active",
        "evidence_ids": ["ev_0123456789abcdef"],
    })
    assert node.type == "test"
    assert node.origin == "structural"
    assert node.evidence_ids == ["ev_0123456789abcdef"]

    for node_type in ("test", "mcp_tool", "cli_command", "measurement"):
        typed = Node.model_validate({
            "id": f"{node_type}:example",
            "type": node_type,
            "name": "example",
        })
        assert typed.type == node_type

    for invalid in (
        {"type": "unknown"},
        {"content_hash": "not-a-digest"},
        {"origin": "unverified"},
        {"status": "deleted"},
    ):
        payload = {
            "id": "measurement:health",
            "type": "measurement",
            "name": "health",
            **invalid,
        }
        with pytest.raises(ValidationError):
            Node.model_validate(payload)


def test_graph_v2_hyperedge_relations_and_provenance_are_bounded():
    from aether.storage.schemas import Hyperedge

    edge = Hyperedge.model_validate({
        "id": "edge_0123456789abcdef",
        "sources": ["module:src/cli-main.ts"],
        "relation": "exposes",
        "targets": ["cli_command:measure"],
        "strength": 1.0,
        "confidence": 0.8,
        "evidence_count": 1,
        "evidence_ids": ["ev_0123456789abcdef"],
        "origin": "structural",
        "status": "active",
    })
    assert edge.relation == "exposes"
    assert edge.model_dump()["evidence_ids"] == ["ev_0123456789abcdef"]

    for relation in ("tested_by", "exposes", "measured_as", "regressed_by"):
        related = Hyperedge.model_validate({
            "sources": ["module:src/a.ts"],
            "relation": relation,
            "targets": ["measurement:health"],
        })
        assert related.relation == relation

    for invalid in (
        {"relation": "unknown"},
        {"strength": 1.01},
        {"confidence": -0.01},
        {"origin": "invented"},
        {"status": "deleted"},
    ):
        payload = {
            "sources": ["module:src/a.ts"],
            "relation": "tested_by",
            "targets": ["test:tests/a.test.ts"],
            **invalid,
        }
        with pytest.raises(ValidationError):
            Hyperedge.model_validate(payload)


def test_graph_v2_legacy_hyperedges_keep_conservative_provenance_defaults():
    from aether.storage.schemas import Hyperedge

    legacy = Hyperedge.model_validate({
        "sources": ["module:src/legacy.ts"],
        "relation": "implements",
        "targets": ["concept:legacy-api"],
        "strength": 0.7,
        "confidence": 0.6,
        "evidence_count": 1,
        "updated_at": "2026-12-08T03:00:00Z",
    })
    assert legacy.origin == "hypothesis"
    assert legacy.status == "active"
    assert legacy.evidence_ids == []


def test_graph_v2_schema_retains_legacy_node_and_relation_vocabulary():
    from aether.storage.schemas import Hyperedge, Node

    legacy_node = Node.model_validate({"id": "owner", "name": "Owner", "sti": 0})
    assert legacy_node.type == "concept"

    for relation in ("focuses_on", "prefers"):
        edge = Hyperedge.model_validate({
            "sources": ["owner"],
            "relation": relation,
            "targets": ["goal"],
            "strength": 0.8,
            "confidence": 0.9,
        })
        assert edge.relation == relation


def test_evidence_model_infers_trace_origin_without_changing_ground_class():
    base = {
        "id": "ev-origin-test",
        "method": "indexer@2",
        "input_hash": "sha256:" + "d" * 64,
        "quality": 0.8,
        "created_at": "2026-12-09T00:00:00Z",
    }
    derived = Evidence.model_validate({**base, "class": "E1"})
    anchored = Evidence.model_validate({**base, "id": "ev-anchor", "class": "E2"})
    simulated = Evidence.model_validate({**base, "id": "ev-sim", "class": "E0"})
    assert derived.trace_origin == "DERIVED"
    assert anchored.trace_origin == "ANCHORED"
    assert simulated.trace_origin == "SIMULATED"
