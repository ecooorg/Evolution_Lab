"""Deterministic structural index with provenance-bound E1 evidence."""
import hashlib
import json
import os
import re
from pathlib import Path

from aether.core.evidence import record_evidence
from aether.core.hypergraph import load_graph, save_graph, _normalize_graph
from aether.storage.db import connect

INDEXER_VERSION = "indexer@3"
SKIP_DIRS = {".git", "node_modules", "dist", "dist-tests", "__pycache__"}
MAX_DEPTH = 32
IMPORT_RE = re.compile(r"""\b(?:import|export)\s+(?:type\s+)?(?:[^'";]*?\s+from\s*)?['"]([^'"]+)['"]""")
DYNAMIC_IMPORT_RE = re.compile(r"""\bimport\(\s*['"]([^'"]+)['"]\s*\)""")
EXPORT_RE = re.compile(r"""\bexport\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let|var|interface|type|enum)\s+([A-Za-z_$][\w$]*)""")
EXPORT_LIST_RE = re.compile(r"""\bexport\s*\{([^}]+)\}""")
MCP_TOOL_RE = re.compile(r"""\bname\s*:\s*['"]([a-zA-Z0-9_.-]+)['"]""")
CLI_CASE_RE = re.compile(r"""\bcase\s+['"]([a-z][a-z0-9-]*)['"]\s*:""")


def _walk_ts(root):
    root = Path(root)
    found = []
    if not root.is_dir():
        return found
    for current, directories, names in os.walk(root, followlinks=False):
        current_path = Path(current)
        depth = len(current_path.relative_to(root).parts)
        directories[:] = sorted(
            name for name in directories if name not in SKIP_DIRS
            and not (current_path / name).is_symlink() and depth < MAX_DEPTH
        )
        for name in sorted(names):
            path = current_path / name
            if path.suffix == ".ts" and path.is_file() and not path.is_symlink():
                found.append(path)
    return sorted(found, key=lambda item: item.relative_to(root).as_posix())


def _resolve_import(source, specifier, source_root, module_paths):
    if not specifier.startswith("."):
        return None
    base = (source.parent / specifier).resolve()
    candidates = [base]
    if base.suffix in {".js", ".mjs"}:
        candidates.insert(0, base.with_suffix(".ts"))
    elif not base.suffix:
        candidates.extend((base.with_suffix(".ts"), base / "index.ts"))
    for candidate in candidates:
        try:
            if candidate.is_relative_to(source_root):
                relative = candidate.relative_to(source_root).as_posix()
                if relative in module_paths:
                    return relative
        except (OSError, ValueError):
            continue
    return None


def _resolve_test_import(source, specifier, repository_root, source_root, module_paths):
    """Resolve test imports against source files, including compiled dist/*.js paths."""
    resolved = _resolve_import(source, specifier, source_root, module_paths)
    if resolved is not None:
        return resolved
    if not specifier.startswith("."):
        return None
    candidate = (source.parent / specifier).resolve()
    try:
        relative = candidate.relative_to(repository_root / "dist")
    except ValueError:
        return None
    if relative.suffix in {".js", ".mjs"}:
        relative = relative.with_suffix(".ts")
    elif not relative.suffix:
        relative = relative.with_suffix(".ts")
    normalized = relative.as_posix()
    return normalized if normalized in module_paths else None


def _exports(text):
    names = set(EXPORT_RE.findall(text))
    for group in EXPORT_LIST_RE.findall(text):
        for item in group.split(","):
            name = item.strip().split(" as ")[0].strip()
            if re.fullmatch(r"[A-Za-z_$][\w$]*", name):
                names.add(name)
    return sorted(names)


def _digest(value):
    return "sha256:" + hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _edge(source, relation, target, evidence_id):
    identity = {"sources": [source], "relation": relation, "targets": [target]}
    edge_id = "edge_" + hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:24]
    return {
        **identity, "id": edge_id, "strength": 1.0, "confidence": 0.8,
        "evidence_count": 1, "evidence_ids": [evidence_id],
        "origin": "structural", "status": "active",
    }


def _attach_e1(entity_kind, entity_id, payload):
    digest = _digest({"indexer": INDEXER_VERSION, "kind": entity_kind,
                      "id": entity_id, "payload": payload})
    result = record_evidence(None, "E1", INDEXER_VERSION, digest, quality=1.0, include_timestamp=True)
    return result["id"], result["created_at"]


def index_repository(root=None, source_root=None, graph=None):
    """Build a deterministic, provenance-backed graph without model or shell execution."""
    repository_root = Path(root).resolve() if root else Path(__file__).resolve().parents[2]
    sources = Path(source_root).resolve() if source_root else repository_root / "src"
    if not sources.is_relative_to(repository_root):
        raise ValueError("source_root must be inside the repository root")
    module_files = _walk_ts(sources)
    module_paths = {path.relative_to(sources).as_posix() for path in module_files}
    tests_root = repository_root / "tests"
    test_files = [p for p in _walk_ts(tests_root) if p.name.endswith((".test.ts", ".spec.ts"))]
    nodes, edges = {}, {}

    def add_node(node):
        evidence_id, verified_at = _attach_e1("node", node["id"], {
            "content_hash": node.get("content_hash"), "path": node.get("path"),
            "type": node["type"], "name": node["name"],
        })
        node["evidence_ids"] = [evidence_id]
        node.setdefault("first_seen", verified_at)
        node["last_verified"] = verified_at
        node["updated_at"] = verified_at
        nodes[node["id"]] = node

    def add_edge(source, relation, target):
        evidence_id, verified_at = _attach_e1("edge", "|".join((source, relation, target)), {
            "source_hash": nodes.get(source, {}).get("content_hash"),
            "target_hash": nodes.get(target, {}).get("content_hash"),
        })
        edge = _edge(source, relation, target, evidence_id)
        edge["updated_at"] = verified_at
        edges[(source, relation, target)] = edge

    for path in module_files:
        repo_path = path.relative_to(repository_root).as_posix()
        text = path.read_text(encoding="utf-8")
        node_id = "module:" + repo_path
        add_node({
            "id": node_id, "type": "module", "name": path.name, "path": repo_path,
            "content_hash": "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest(),
            "origin": "structural", "status": "active", "sti": 0.0,
            "indexer": INDEXER_VERSION, "exports": _exports(text),
        })
        imports = set(IMPORT_RE.findall(text) + DYNAMIC_IMPORT_RE.findall(text))
        for specifier in sorted(imports):
            target = _resolve_import(path, specifier, sources, module_paths)
            if target is not None:
                target_id = "module:" + (sources / target).relative_to(repository_root).as_posix()
                add_edge(node_id, "imports", target_id)

    direct_test_targets = {}
    for path in test_files:
        repo_path = path.relative_to(repository_root).as_posix()
        text = path.read_text(encoding="utf-8")
        node_id = "test:" + repo_path
        add_node({
            "id": node_id, "type": "test", "name": path.name, "path": repo_path,
            "content_hash": "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest(),
            "origin": "structural", "status": "active", "sti": 0.0,
            "indexer": INDEXER_VERSION,
        })
        imports = set(IMPORT_RE.findall(text) + DYNAMIC_IMPORT_RE.findall(text))
        for specifier in sorted(imports):
            target = _resolve_test_import(path, specifier, repository_root, sources, module_paths)
            if target is not None:
                target_id = "module:" + (sources / target).relative_to(repository_root).as_posix()
                add_edge(target_id, "tested_by", node_id)
                direct_test_targets.setdefault(node_id, set()).add(target_id)

    import_adjacency = {}
    for edge in edges.values():
        if edge["sources"] and edge["relation"] == "imports":
            import_adjacency.setdefault(edge["sources"][0], set()).update(edge["targets"])
    for test_id, direct_targets in direct_test_targets.items():
        visited = set(direct_targets)
        pending = list(sorted(direct_targets))
        while pending:
            current_id = pending.pop()
            for dependency_id in sorted(import_adjacency.get(current_id, set())):
                if dependency_id in visited:
                    continue
                visited.add(dependency_id)
                pending.append(dependency_id)
                add_edge(dependency_id, "exercised_by", test_id)

    mcp_files = [path for path in module_files if path.name.startswith("mcp-tools-")]
    for path in mcp_files:
        source_id = "module:" + path.relative_to(repository_root).as_posix()
        for name in sorted(set(MCP_TOOL_RE.findall(path.read_text(encoding="utf-8")))):
            tool_id = "mcp_tool:" + name
            add_node({"id": tool_id, "type": "mcp_tool", "name": name,
                      "path": path.relative_to(repository_root).as_posix(),
                      "origin": "structural", "status": "active", "sti": 0.0,
                      "indexer": INDEXER_VERSION})
            add_edge(source_id, "exposes", tool_id)

    for path in module_files:
        if "cli" not in path.name.casefold():
            continue
        source_id = "module:" + path.relative_to(repository_root).as_posix()
        for name in sorted(set(CLI_CASE_RE.findall(path.read_text(encoding="utf-8")))):
            command_id = "cli_command:" + name
            add_node({"id": command_id, "type": "cli_command", "name": name,
                      "path": path.relative_to(repository_root).as_posix(),
                      "origin": "structural", "status": "active", "sti": 0.0,
                      "indexer": INDEXER_VERSION})
            add_edge(source_id, "exposes", command_id)

    degree = {node_id: 0 for node_id in nodes}
    for edge in edges.values():
        for node_id in set(edge["sources"] + edge["targets"]):
            if node_id in degree:
                degree[node_id] += 1
    max_degree = max(degree.values(), default=0)
    for node_id, node in nodes.items():
        centrality = degree[node_id] / max_degree if max_degree else 0.0
        evidence_depth = min(1.0, len(node.get("evidence_ids", [])) / 3.0)
        node["sti"] = round(0.8 * centrality + 0.2 * evidence_depth, 6)

    current = graph if graph is not None else load_graph()
    kept_nodes = [
        item for item in current.get("nodes", [])
        if not (item.get("origin") == "structural"
                and str(item.get("path", "")).startswith(("src/", "tests/")))
    ]
    kept_edges = [item for item in current.get("hyperedges", []) if item.get("origin") != "structural"]
    merged_nodes = {item["id"]: item for item in kept_nodes}
    merged_nodes.update(nodes)
    merged_edges = {
        (tuple(item["sources"]), item["relation"], tuple(item["targets"])): item
        for item in kept_edges
    }
    merged_edges.update({(tuple(item["sources"]), item["relation"], tuple(item["targets"])): item
                         for item in edges.values()})
    result = _normalize_graph({
        "schema_version": 2,
        "nodes": sorted(merged_nodes.values(), key=lambda item: item["id"]),
        "hyperedges": sorted(merged_edges.values(),
                             key=lambda item: (tuple(item["sources"]), item["relation"], tuple(item["targets"]))),
    })
    changed = result != _normalize_graph(current)
    if graph is None and changed:
        save_graph(result)
    if graph is None:
        referenced = {evidence_id for item in result.get("nodes", []) + result.get("hyperedges", [])
                      for evidence_id in item.get("evidence_ids", [])}
        with connect() as db:
            db.execute("CREATE TEMP TABLE current_indexer_evidence(id TEXT PRIMARY KEY)")
            db.executemany("INSERT OR IGNORE INTO current_indexer_evidence(id) VALUES(?)", [(item,) for item in referenced])
            db.execute("""DELETE FROM evidence WHERE class='E1' AND method LIKE 'indexer@%' AND method<>?
                         AND id NOT IN (SELECT id FROM current_indexer_evidence)""", (INDEXER_VERSION,))
    return {
        "indexer": INDEXER_VERSION, "modules": len(module_files), "tests": len(test_files),
        "nodes": len(nodes), "hyperedges": len(edges),
        "mcp_tools": sum(1 for item in nodes.values() if item["type"] == "mcp_tool"),
        "tested_by_edges": sum(1 for item in edges.values() if item["relation"] == "tested_by"),
        "exercised_by_edges": sum(1 for item in edges.values() if item["relation"] == "exercised_by"),
        "changed": changed,
        "coverage": 1.0 if module_files else 0.0, "graph": result,
    }
