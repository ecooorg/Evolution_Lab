import json

import pytest

from aether.core import hypergraph


def test_missing_graph_loads_as_empty_v2_without_writing(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(hypergraph, "GRAPH", path)

    assert hypergraph.load_graph() == {
        "schema_version": 2,
        "nodes": [],
        "hyperedges": [],
    }
    assert not path.exists()


def test_v1_graph_migrates_in_memory_then_persists_idempotently(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(hypergraph, "GRAPH", path)
    legacy = {
        "schema_version": 1,
        "nodes": [{
            "id": "module:src/legacy.ts",
            "type": "module",
            "name": "legacy.ts",
            "sti": 0.25,
            "updated_at": None,
        }],
        "hyperedges": [{
            "sources": ["module:src/legacy.ts"],
            "relation": "implements",
            "targets": ["concept:legacy"],
            "strength": 0.7,
            "confidence": 0.6,
            "evidence_count": 1,
            "updated_at": "2026-12-08T03:00:00Z",
        }],
    }
    original = json.dumps(legacy, indent=2) + "\n"
    path.write_text(original, encoding="utf-8")

    migrated = hypergraph.load_graph()
    assert migrated["schema_version"] == 2
    assert migrated["nodes"][0]["path"] == "src/legacy.ts"
    assert migrated["nodes"][0]["origin"] == "hypothesis"
    assert migrated["nodes"][0]["evidence_ids"] == []
    assert migrated["hyperedges"][0]["origin"] == "hypothesis"
    assert migrated["hyperedges"][0]["evidence_ids"] == []
    assert migrated["hyperedges"][0]["id"].startswith("edge_")
    assert path.read_text(encoding="utf-8") == original

    hypergraph.save_graph(migrated)
    persisted = path.read_bytes()
    assert json.loads(persisted)["schema_version"] == 2
    assert hypergraph.load_graph() == migrated

    hypergraph.save_graph(hypergraph.load_graph())
    assert path.read_bytes() == persisted


def test_empty_v1_graph_is_readable_and_first_write_migrates(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(hypergraph, "GRAPH", path)
    path.write_text('{"schema_version":1,"nodes":[],"hyperedges":[]}\n', encoding="utf-8")

    graph = hypergraph.load_graph()
    assert graph == {"schema_version": 2, "nodes": [], "hyperedges": []}
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == 1

    hypergraph.save_graph(graph)
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == 2


def test_save_is_atomic_when_replace_fails(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(hypergraph, "GRAPH", path)
    original = b'{"schema_version":1,"nodes":[],"hyperedges":[]}\n'
    path.write_bytes(original)

    def fail_replace(_source, _destination):
        raise OSError("simulated atomic replace failure")

    monkeypatch.setattr(hypergraph.os, "replace", fail_replace)
    with pytest.raises(OSError, match="simulated"):
        hypergraph.save_graph(hypergraph.load_graph())

    assert path.read_bytes() == original
    assert list(tmp_path.glob(".knowledge_graph.json.*.tmp")) == []


def test_size_limit_rejects_before_replacing_existing_graph(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(hypergraph, "GRAPH", path)
    original = b'{"schema_version":1,"nodes":[],"hyperedges":[]}\n'
    path.write_bytes(original)
    monkeypatch.setattr(hypergraph, "MAX_GRAPH_BYTES", 32)

    with pytest.raises(ValueError, match="2 MiB"):
        hypergraph.save_graph({
            "schema_version": 2,
            "nodes": [{"id": "module:src/a.ts", "type": "module", "name": "a" * 100}],
            "hyperedges": [],
        })

    assert path.read_bytes() == original


def test_unknown_schema_version_and_malformed_graph_fail_closed(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(hypergraph, "GRAPH", path)
    path.write_text('{"schema_version":3,"nodes":[],"hyperedges":[]}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="unsupported"):
        hypergraph.load_graph()

    path.write_text('{"schema_version":1,"nodes":{},"hyperedges":[]}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="arrays"):
        hypergraph.load_graph()


def test_add_fact_persists_v2_edge_with_conservative_provenance(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(hypergraph, "GRAPH", path)

    result = hypergraph.add_fact(
        ["module:src/a.ts"], "implements", ["concept:api"], 0.8, 0.7
    )
    assert result["conflict"] is False
    assert result["edge"]["origin"] == "hypothesis"
    assert result["edge"]["status"] == "active"
    assert result["edge"]["id"].startswith("edge_")
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == 2


def test_hypothesis_edges_are_excluded_from_spreading_activation_by_default(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(hypergraph, "GRAPH", path)
    hypergraph.save_graph({
        "schema_version": 2,
        "nodes": [
            {"id": "concept:a", "type": "concept", "name": "a"},
            {"id": "concept:b", "type": "concept", "name": "b"},
        ],
        "hyperedges": [{
            "sources": ["concept:a"], "relation": "related_to", "targets": ["concept:b"],
            "strength": 1, "confidence": .3, "origin": "hypothesis", "status": "active",
            "evidence_ids": [],
        }],
    })
    assert [x["id"] for x in hypergraph.spreading_activation(["concept:a"], persist=False)] == ["concept:a"]
    expanded = hypergraph.spreading_activation(["concept:a"], persist=False, include_hypotheses=True)
    assert {x["id"] for x in expanded} == {"concept:a", "concept:b"}


def test_add_fact_caps_hypothesis_confidence(tmp_path, monkeypatch):
    path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(hypergraph, "GRAPH", path)
    result = hypergraph.add_fact(["concept:a"], "related_to", ["concept:b"], .8, .99)
    assert result["edge"]["confidence"] == .3
