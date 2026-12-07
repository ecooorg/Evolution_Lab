from pathlib import Path
from aether.core.hypergraph import load_graph,save_graph

ROOT=Path(__file__).resolve().parents[2]


def inspect_repository(root=None):
    source_root=Path(root) if root else ROOT/"src"
    graph=load_graph()
    known={node["id"] for node in graph["nodes"]}
    files=sorted(source_root.glob("*.ts")) if source_root.exists() else []
    added=0
    for path in files:
        node_id="module:"+path.relative_to(ROOT).as_posix()
        if node_id not in known:
            graph["nodes"].append({"id":node_id,"type":"module","name":path.name,"sti":.25,"updated_at":None})
            added+=1
    save_graph(graph)
    return {"indexed":added,"total":len(files),"coverage":added/len(files) if files else 0.0}
