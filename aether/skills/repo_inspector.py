"""Repository inspection backed by the deterministic structural indexer."""
import hashlib
from pathlib import Path

from aether.core.hypergraph import load_graph, save_graph
from aether.skills.structural_indexer import (
    INDEXER_VERSION, _attach_e1, _walk_ts, index_repository,
)

ROOT = Path(__file__).resolve().parents[2]


def inspect_repository(root=None):
    """Refresh the real graph; retain the legacy external-source-root inspection API."""
    if root is None:
        result = index_repository()
        return {
            "indexed": result["nodes"],
            "total": result["modules"] + result["tests"],
            "coverage": result["coverage"],
            "hyperedges": result["hyperedges"],
            "changed": result["changed"],
            "indexer": result["indexer"],
        }

    source_root = Path(root).resolve()
    if source_root.is_relative_to(ROOT):
        result = index_repository(source_root=source_root)
        return {
            "indexed": result["nodes"],
            "total": result["modules"] + result["tests"],
            "coverage": result["coverage"],
            "hyperedges": result["hyperedges"],
            "changed": result["changed"],
            "indexer": result["indexer"],
        }

    graph = load_graph()
    nodes = {node["id"]: node for node in graph.get("nodes", [])}
    files = _walk_ts(source_root)
    added = 0
    for path in files:
        relative = path.relative_to(source_root).as_posix()
        node_id = "module:" + relative
        content_hash = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
        node = {
            "id": node_id, "type": "module", "name": path.name,
            "path": relative, "content_hash": content_hash,
            "origin": "structural", "status": "active", "evidence_ids": [],
            "sti": 0.0, "indexer": INDEXER_VERSION,
        }
        node["evidence_ids"] = [_attach_e1("node", node_id, {
            "content_hash": content_hash, "path": relative,
            "type": "module", "name": path.name,
        })]
        if node_id not in nodes or nodes[node_id] != node:
            nodes[node_id] = node
            added += 1
    graph["nodes"] = sorted(nodes.values(), key=lambda item: item["id"])
    save_graph(graph)
    return {
        "indexed": added, "total": len(files),
        "coverage": 1.0 if files else 0.0, "hyperedges": 0,
        "changed": bool(added), "indexer": INDEXER_VERSION,
    }
