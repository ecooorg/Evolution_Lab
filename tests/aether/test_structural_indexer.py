import re
from pathlib import Path

from aether.skills.structural_indexer import INDEXER_VERSION, index_repository


def _write(root, relative, content):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_indexer_is_deterministic_and_resolves_nested_index_imports(tmp_path):
    _write(tmp_path, "src/main.ts", "import { value } from './nested'; export const main = value;\n")
    _write(tmp_path, "src/nested/index.ts", "export const value = 1;\n")
    _write(tmp_path, "src/alpha/shared.ts", "export const alpha = true;\n")
    _write(tmp_path, "src/beta/shared.ts", "export const beta = true;\n")
    _write(tmp_path, "tests/main.test.ts", "import { main } from '../dist/main.js';\n")
    (tmp_path / "src/nested/cycle").symlink_to(tmp_path / "src", target_is_directory=True)
    first = index_repository(root=tmp_path)
    second = index_repository(root=tmp_path)
    assert first["indexer"] == INDEXER_VERSION
    assert first["modules"] == 4 and first["tests"] == 1
    assert first["graph"] == second["graph"]
    nodes = {item["id"]: item for item in first["graph"]["nodes"]}
    assert "module:src/alpha/shared.ts" in nodes
    assert "module:src/beta/shared.ts" in nodes
    assert nodes["module:src/main.ts"]["content_hash"].startswith("sha256:")
    assert nodes["module:src/main.ts"]["exports"] == ["main"]
    relations = {item["relation"] for item in first["graph"]["hyperedges"]}
    assert {"imports", "tested_by"} <= relations
    tested_edges = [edge for edge in first["graph"]["hyperedges"] if edge["relation"] == "tested_by"]
    assert len(tested_edges) == 1
    assert tested_edges[0]["sources"] == ["module:src/main.ts"]
    exercised = [edge for edge in first["graph"]["hyperedges"] if edge["relation"] == "exercised_by"]
    assert any(edge["sources"] == ["module:src/nested/index.ts"] for edge in exercised)
    assert len({node["sti"] for node in first["graph"]["nodes"] if node["type"] == "module"}) > 1
    assert all(nodes[key].get("last_verified") and nodes[key].get("updated_at")
               for key in nodes if nodes[key]["origin"] == "structural")


def test_indexer_ignores_external_imports_and_symlinked_files(tmp_path):
    _write(tmp_path, "src/main.ts", "import fs from 'node:fs'; import x from './linked';\n")
    outside = tmp_path / "outside.ts"
    outside.write_text("export const secret = true;\n", encoding="utf-8")
    (tmp_path / "src/linked.ts").symlink_to(outside)
    result = index_repository(root=tmp_path)
    ids = {item["id"] for item in result["graph"]["nodes"]}
    assert result["modules"] == 1
    assert "module:src/linked.ts" not in ids
    assert not result["graph"]["hyperedges"]


def test_indexer_preserves_non_structural_graph_knowledge(tmp_path):
    _write(tmp_path, "src/main.ts", "export const main = true;\n")
    graph = {"schema_version": 2, "nodes": [
        {"id": "concept:owner", "type": "concept", "name": "owner",
         "origin": "hypothesis", "status": "active", "evidence_ids": []}],
        "hyperedges": []}
    result = index_repository(root=tmp_path, graph=graph)
    ids = {item["id"] for item in result["graph"]["nodes"]}
    assert "concept:owner" in ids and "module:src/main.ts" in ids



def test_indexer_discovers_only_real_mcp_tool_registry_definitions(tmp_path):
    _write(tmp_path, "src/mcp-server.ts", "const server = { name: 'reverse' };\n")
    _write(tmp_path, "src/mcp-tools-demo.ts", """
export const tools = [
  { name: 'inspect_target', description: 'Inspect' },
  { name: 'run_benchmark', description: 'Benchmark' },
];
""")
    result = index_repository(root=tmp_path)
    nodes = {item["id"]: item for item in result["graph"]["nodes"]}
    assert result["mcp_tools"] == 2
    assert "mcp_tool:inspect_target" in nodes
    assert "mcp_tool:run_benchmark" in nodes
    assert "mcp_tool:reverse" not in nodes
    exposed = [edge for edge in result["graph"]["hyperedges"] if edge["relation"] == "exposes"]
    assert len(exposed) == 2


def test_repository_indexer_matches_documented_mcp_count_and_links_test_coverage():
    repository_root = Path(__file__).resolve().parents[2]
    docs = (repository_root / "docs/MCP.md").read_text(encoding="utf-8")
    match = re.search(r"The server exposes \*\*(\d+) tools\*\*", docs)
    assert match, "docs/MCP.md must declare the generated tool count"
    result = index_repository(
        root=repository_root,
        graph={"schema_version": 2, "nodes": [], "hyperedges": []},
    )
    assert result["mcp_tools"] == int(match.group(1)) == 78
    assert result["tested_by_edges"] > 0
    assert result["exercised_by_edges"] > 0
    ids = {node["id"] for node in result["graph"]["nodes"]}
    assert "mcp_tool:reverse" not in ids
    assert all(
        node.get("last_verified") and node.get("updated_at")
        for node in result["graph"]["nodes"]
        if node["origin"] == "structural"
    )
