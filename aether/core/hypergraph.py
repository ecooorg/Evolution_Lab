import json
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
GRAPH=ROOT/"aether/memory/knowledge_graph.json"


def load_graph():
    if not GRAPH.exists(): return {"schema_version":1,"nodes":[],"hyperedges":[]}
    return json.loads(GRAPH.read_text(encoding="utf-8"))


def save_graph(graph):
    GRAPH.parent.mkdir(parents=True,exist_ok=True)
    GRAPH.write_text(json.dumps(graph,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


def add_fact(sources,relation,targets,strength,confidence,evidence_count=1):
    graph=load_graph()
    edge={"sources":list(sources),"relation":relation,"targets":list(targets),
          "strength":max(0,min(1,strength)),"confidence":max(0,min(1,confidence)),
          "evidence_count":max(0,int(evidence_count)),"updated_at":datetime.now(timezone.utc).isoformat()}
    for old in graph["hyperedges"]:
        same=old["sources"]==edge["sources"] and old["relation"]==relation and old["targets"]==edge["targets"]
        if same and old["confidence"]>.75 and abs(old["strength"]-edge["strength"])>.5:
            return {"conflict":True,"existing":old,"proposed":edge}
    graph["hyperedges"]=[old for old in graph["hyperedges"] if not
        (old["sources"]==edge["sources"] and old["relation"]==relation and old["targets"]==edge["targets"])]
    graph["hyperedges"].append(edge)
    save_graph(graph)
    return {"conflict":False,"edge":edge}


def spreading_activation(seed_ids,depth=2,decay=.65,persist=True):
    graph=load_graph()
    nodes={n["id"]:n for n in graph["nodes"]}
    activation={key:1.0 for key in seed_ids}
    frontier=set(seed_ids)
    for _ in range(max(0,min(depth,4))):
        nxt=set()
        for edge in graph["hyperedges"]:
            group=set(edge["sources"]+edge["targets"])
            touched=frontier & group
            if touched:
                prior=max(activation[x] for x in touched)
                weight=edge["strength"]*edge["confidence"]*decay
                for node_id in group-frontier:
                    value=prior*weight
                    if value>activation.get(node_id,0):
                        activation[node_id]=value
                        nxt.add(node_id)
        frontier=nxt
    for key,value in activation.items():
        if key in nodes: nodes[key]["sti"]=min(1,max(nodes[key].get("sti",0),value))
    if persist:
        save_graph(graph)
    return sorted([{"id":k,"activation":v,"node":nodes.get(k)} for k,v in activation.items()],
                  key=lambda x:x["activation"],reverse=True)
