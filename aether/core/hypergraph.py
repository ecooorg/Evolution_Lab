import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from aether.storage.schemas import Hyperedge, Node

ROOT = Path(__file__).resolve().parents[2]
GRAPH = Path(os.getenv("AETHER_GRAPH_PATH", str(ROOT / "aether/memory/knowledge_graph.json")))
MAX_GRAPH_BYTES = 2 * 1024 * 1024
EMPTY_GRAPH = {"schema_version": 2, "nodes": [], "hyperedges": []}


def _edge_id(edge):
    identity = {
        "sources": edge["sources"],
        "relation": edge["relation"],
        "targets": edge["targets"],
    }
    canonical = json.dumps(identity, sort_keys=True, separators=(",", ":"))
    return "edge_" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


def _normalize_node(value):
    if not isinstance(value, dict):
        raise ValueError("graph node must be an object")
    try:
        validated = Node.model_validate(value)
    except Exception as exc:
        raise ValueError("graph node does not match the supported schema") from exc
    node = dict(value)
    node.update(validated.model_dump(mode="json", exclude_none=False))
    if node["type"] == "module" and not node.get("path"):
        prefix = "module:"
        if node["id"].startswith(prefix):
            node["path"] = node["id"][len(prefix):]
    return node


def _normalize_edge(value):
    if not isinstance(value, dict):
        raise ValueError("graph hyperedge must be an object")
    try:
        validated = Hyperedge.model_validate(value)
    except Exception as exc:
        raise ValueError("graph hyperedge does not match the supported schema") from exc
    edge = dict(value)
    edge.update(validated.model_dump(mode="json", exclude_none=False))
    if not edge.get("id"):
        edge["id"] = _edge_id(edge)
    return edge


def _normalize_graph(graph):
    if not isinstance(graph, dict):
        raise ValueError("graph root must be an object")
    version = graph.get("schema_version", 1)
    if version not in (1, 2):
        raise ValueError(f"unsupported knowledge graph schema version: {version}")
    nodes = graph.get("nodes", [])
    hyperedges = graph.get("hyperedges", [])
    if not isinstance(nodes, list) or not isinstance(hyperedges, list):
        raise ValueError("graph nodes and hyperedges must be arrays")

    normalized = dict(graph)
    normalized["schema_version"] = 2
    normalized["nodes"] = [_normalize_node(node) for node in nodes]
    normalized["hyperedges"] = [_normalize_edge(edge) for edge in hyperedges]
    return normalized


def load_graph():
    """Read v1 or v2 without mutating the file; v1 is upgraded in memory."""
    if not GRAPH.exists():
        return dict(EMPTY_GRAPH)
    if GRAPH.stat().st_size > MAX_GRAPH_BYTES:
        raise ValueError("knowledge graph exceeds the 2 MiB size limit")
    try:
        graph = json.loads(GRAPH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("knowledge graph is unreadable") from exc
    return _normalize_graph(graph)


def save_graph(graph):
    """Validate and atomically persist the graph in v2 format."""
    normalized = _normalize_graph(graph)
    rendered = json.dumps(
        normalized, indent=2, ensure_ascii=False, allow_nan=False
    ) + "\n"
    payload = rendered.encode("utf-8")
    if len(payload) > MAX_GRAPH_BYTES:
        raise ValueError("knowledge graph exceeds the 2 MiB size limit")

    GRAPH.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{GRAPH.name}.", suffix=".tmp", dir=GRAPH.parent
    )
    try:
        with os.fdopen(descriptor, "wb") as temporary:
            temporary.write(payload)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_name, GRAPH)
        if os.name == "posix":
            directory_fd = os.open(GRAPH.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise
    return normalized


def add_fact(sources, relation, targets, strength, confidence, evidence_count=1):
    graph = load_graph()
    edge = {
        "sources": list(sources),
        "relation": relation,
        "targets": list(targets),
        "strength": max(0, min(1, strength)),
        "confidence": max(0, min(0.30, confidence)),
        "evidence_count": max(0, int(evidence_count)),
        "origin": "hypothesis",
        "status": "active",
        "evidence_ids": [],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    for old in graph["hyperedges"]:
        same = (
            old["sources"] == edge["sources"]
            and old["relation"] == relation
            and old["targets"] == edge["targets"]
        )
        if same and old["confidence"] > 0.75 and abs(old["strength"] - edge["strength"]) > 0.5:
            from aether.core.evidence import record_contradiction
            contradiction_id = record_contradiction(old, edge, "high_confidence_strength_delta")
            return {"conflict": True, "contradiction_id": contradiction_id,
                    "existing": old, "proposed": edge}
        if same and old["confidence"] > 0.75:
            return {"conflict": False, "preserved": True, "edge": old}
    graph["hyperedges"] = [
        old for old in graph["hyperedges"]
        if not (
            old["sources"] == edge["sources"]
            and old["relation"] == relation
            and old["targets"] == edge["targets"]
        )
    ]
    graph["hyperedges"].append(edge)
    saved = save_graph(graph)
    return {"conflict": False, "edge": saved["hyperedges"][-1]}


def spreading_activation(seed_ids, depth=2, decay=0.65, persist=True, include_hypotheses=False):
    graph = load_graph()
    nodes = {node["id"]: node for node in graph["nodes"]}
    activation = {key: 1.0 for key in seed_ids}
    frontier = set(seed_ids)
    for _ in range(max(0, min(depth, 4))):
        next_frontier = set()
        for edge in graph["hyperedges"]:
            if edge.get("origin") == "hypothesis" and not include_hypotheses:
                continue
            group = set(edge["sources"] + edge["targets"])
            touched = frontier & group
            if touched:
                prior = max(activation[key] for key in touched)
                weight = edge["strength"] * edge["confidence"] * decay
                for node_id in group - frontier:
                    value = prior * weight
                    if value > activation.get(node_id, 0):
                        activation[node_id] = value
                        next_frontier.add(node_id)
        frontier = next_frontier
    for key, value in activation.items():
        if key in nodes:
            nodes[key]["sti"] = min(1, max(nodes[key].get("sti", 0), value))
    if persist:
        save_graph(graph)
    return sorted(
        [
            {"id": key, "activation": value, "node": nodes.get(key)}
            for key, value in activation.items()
        ],
        key=lambda item: item["activation"],
        reverse=True,
    )
