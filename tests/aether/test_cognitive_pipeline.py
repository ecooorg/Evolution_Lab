import json
from aether.core import hypergraph, memory, sleep_engine
from aether.storage import db


def test_hypergraph_spreading_activation_propagates_truth_weight(tmp_path,monkeypatch):
    graph_path=tmp_path/"graph.json"
    graph_path.write_text(json.dumps({
        "schema_version":1,
        "nodes":[{"id":"owner","name":"Owner","sti":0.0},{"id":"goal","name":"Goal","sti":0.0}],
        "hyperedges":[{"sources":["owner"],"relation":"focuses_on","targets":["goal"],
                       "strength":0.8,"confidence":0.9,"evidence_count":2}]
    }),encoding="utf-8")
    monkeypatch.setattr(hypergraph,"GRAPH",graph_path)
    activated=hypergraph.spreading_activation(["owner"],depth=1,decay=0.65)
    goal=next(item for item in activated if item["id"]=="goal")
    assert goal["activation"]==0.8*0.9*0.65
    stored=json.loads(graph_path.read_text(encoding="utf-8"))
    assert next(node for node in stored["nodes"] if node["id"]=="goal")["sti"]>0


def test_hypergraph_detects_high_confidence_contradiction(tmp_path,monkeypatch):
    graph_path=tmp_path/"graph.json"
    graph_path.write_text(json.dumps({"schema_version":1,"nodes":[],"hyperedges":[]}),encoding="utf-8")
    monkeypatch.setattr(hypergraph,"GRAPH",graph_path)
    hypergraph.add_fact(["owner"],"prefers",["concise"],0.95,0.95)
    conflict=hypergraph.add_fact(["owner"],"prefers",["concise"],0.05,0.95)
    assert conflict["conflict"] is True


def test_archival_memory_recall_retrieves_previous_episode(tmp_path,monkeypatch):
    monkeypatch.setattr(db,"DB_PATH",tmp_path/"archive.db")
    db.remember("Owner asked to finish the authenticated Aether chat","owner_turn")
    hits=memory.archival_memory_search("authenticated Aether chat",5)
    assert hits and hits[0]["source"]=="owner_turn"


def test_sleep_cycle_consolidates_without_model_key(tmp_path,monkeypatch):
    monkeypatch.setattr(db,"DB_PATH",tmp_path/"sleep.db")
    monkeypatch.setattr(sleep_engine,"inspect_repository",lambda:{"indexed":4,"total":4,"coverage":1.0})
    monkeypatch.setattr(sleep_engine,"has_api_key",lambda:False)
    monkeypatch.setattr(sleep_engine,"spreading_activation",lambda seeds:[])
    result=sleep_engine.sleep_cycle()
    assert result["status"]=="completed"
    assert result["inspection"]["coverage"]==1.0
    assert result["reflection_status"]=="skipped"
    assert db.recent_reflections(1)[0]["outcome"]=="consolidated"
