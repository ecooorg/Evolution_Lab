
from aether.core.evidence import evidence_for_edge, check_graph_invariants
from aether.skills.structural_indexer import INDEXER_VERSION, index_repository
from aether.storage import db


def _write(root, relative, content):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_structural_indexer_attaches_e1_and_is_incremental_noop(tmp_path, monkeypatch):
    import aether.core.hypergraph as hypergraph

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    monkeypatch.setattr(hypergraph, "GRAPH", tmp_path / "knowledge_graph.json")
    _write(tmp_path, "src/main.ts", "import { value } from './value'; export const main = value;\n")
    _write(tmp_path, "src/value.ts", "export const value = 1;\n")
    _write(tmp_path, "tests/main.test.ts", "import { main } from '../src/main';\n")

    first = index_repository(root=tmp_path)
    second = index_repository(root=tmp_path)
    assert first["indexer"] == INDEXER_VERSION == "indexer@3"
    assert first["changed"] is True
    assert second["changed"] is False
    assert first["graph"] == second["graph"]

    nodes = first["graph"]["nodes"]
    edges = first["graph"]["hyperedges"]
    assert nodes and all(node["evidence_ids"] for node in nodes)
    assert edges and all(edge["evidence_ids"] for edge in edges)
    evidence_lookup = {
        edge["id"]: evidence_for_edge(edge["evidence_ids"]) for edge in edges
    }
    assert all(
        item["class"] == "E1" and item["method"] == INDEXER_VERSION
        for records in evidence_lookup.values() for item in records
    )
    assert check_graph_invariants(first["graph"], evidence_lookup)["valid"]


def test_structural_content_change_rotates_e1_provenance(tmp_path, monkeypatch):
    import aether.core.hypergraph as hypergraph

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    monkeypatch.setattr(hypergraph, "GRAPH", tmp_path / "knowledge_graph.json")
    source = _write(tmp_path, "src/main.ts", "export const value = 1;\n")
    first = index_repository(root=tmp_path)
    first_id = first["graph"]["nodes"][0]["evidence_ids"][0]

    source.write_text("export const value = 2;\n", encoding="utf-8")
    second = index_repository(root=tmp_path)
    second_id = second["graph"]["nodes"][0]["evidence_ids"][0]
    assert second["changed"] is True
    assert first_id != second_id
