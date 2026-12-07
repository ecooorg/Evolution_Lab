import json
from aether.core import loop as loop_module


def test_owner_turn_uses_archival_memory_and_hypergraph_context(tmp_path,monkeypatch):
    drives=tmp_path/"homeostasis.json"
    drives.write_text(json.dumps({"curiosity":.5,"coherence":.5,"efficiency":.5,"reverse_mastery":.5}),encoding="utf-8")
    monkeypatch.setattr(loop_module,"DRIVES_PATH",drives)
    monkeypatch.setattr(loop_module,"reset_pulse_budget",lambda:None)
    monkeypatch.setattr(loop_module,"load_core_memory",lambda:{"owner_context":"Prefers concise answers","active_focus":[]})
    monkeypatch.setattr(loop_module,"run_reverse",lambda _:{"status":"completed"})
    monkeypatch.setattr(loop_module,"load_settings",lambda:{"runtime":{"global_workspace_capacity":3}})
    monkeypatch.setattr(loop_module,"generate_codelets",lambda *args:[])
    monkeypatch.setattr(loop_module,"update_drives",lambda *args,**kwargs:{"curiosity":.5,"coherence":.5,"efficiency":.5,"reverse_mastery":.5})
    monkeypatch.setattr(loop_module,"load_graph",lambda:{"nodes":[{"id":"memory","name":"Memory"}],"hyperedges":[]})
    monkeypatch.setattr(loop_module,"spreading_activation",lambda seeds,**kwargs:[{"id":"memory","activation":1.0}])
    monkeypatch.setattr(loop_module,"archival_memory_search",lambda query,limit:[{"content":"Previously discussed memory persistence"}])
    monkeypatch.setattr(loop_module,"web_search",lambda query:{"status":"skipped","content":""})
    monkeypatch.setattr(loop_module,"has_api_key",lambda:True)
    monkeypatch.setattr(loop_module,"apply_memory_actions",lambda actions:[{"status":"applied"}])
    monkeypatch.setattr(loop_module,"load_core_memory",lambda:{"owner_context":"Prefers concise answers","active_focus":[]})
    monkeypatch.setattr(loop_module,"remember",lambda *args:None)
    captured={}
    def fake_generate(prompt,**kwargs):
        captured["prompt"]=prompt
        return json.dumps({"reply":"Memory context was used.","memory_actions":[]})
    monkeypatch.setattr(loop_module,"generate",fake_generate)

    result=loop_module.pulse("memory",owner_message=True,conversation_context="earlier turn")

    assert result["owner_response"]=="Memory context was used."
    assert result["archival_memory_hits"]==1
    assert result["knowledge_context"][0]["id"]=="memory"
    assert "Previously discussed memory persistence" in captured["prompt"]
    assert '"activation": 1.0' in captured["prompt"]

def test_private_owner_turn_does_not_persist_content_or_mutate_public_graph(tmp_path,monkeypatch):
    drives=tmp_path/"homeostasis.json"
    drives.write_text(json.dumps({"curiosity":.5,"coherence":.5,"efficiency":.5,"reverse_mastery":.5}),encoding="utf-8")
    monkeypatch.setattr(loop_module,"DRIVES_PATH",drives)
    monkeypatch.setattr(loop_module,"reset_pulse_budget",lambda:None)
    monkeypatch.setattr(loop_module,"load_core_memory",lambda:{"owner_context":"safe"})
    monkeypatch.setattr(loop_module,"run_reverse",lambda _:{"status":"completed"})
    monkeypatch.setattr(loop_module,"load_settings",lambda:{"runtime":{"global_workspace_capacity":3}})
    monkeypatch.setattr(loop_module,"generate_codelets",lambda *args:[])
    monkeypatch.setattr(loop_module,"update_drives",lambda *args,**kwargs:{"curiosity":.5,"coherence":.5,"efficiency":.5,"reverse_mastery":.5})
    monkeypatch.setattr(loop_module,"load_graph",lambda:{"nodes":[{"id":"secret","name":"Secret"}],"hyperedges":[]})
    graph_options={}
    monkeypatch.setattr(loop_module,"spreading_activation",lambda seeds,**kwargs:graph_options.update(kwargs) or [])
    monkeypatch.setattr(loop_module,"archival_memory_search",lambda query,limit:[])
    monkeypatch.setattr(loop_module,"web_search",lambda query:{"status":"skipped","content":""})
    monkeypatch.setattr(loop_module,"has_api_key",lambda:True)
    monkeypatch.setattr(loop_module,"apply_memory_actions",lambda actions:(_ for _ in ()).throw(AssertionError("private memory must not be persisted")))
    persisted=[]
    monkeypatch.setattr(loop_module,"remember",lambda content,source:persisted.append((content,source)))
    monkeypatch.setattr(loop_module,"generate",lambda prompt,**kwargs:json.dumps({
        "reply":"Private answer","memory_actions":[{"action":"append","section":"owner_context","content":"private preference"}]
    }))

    result=loop_module.pulse("secret private message",owner_message=True,conversation_context="prior private context",private_message=True)

    assert result["owner_response"]=="Private answer"
    assert graph_options["persist"] is False
    assert result["memory_actions"][0]["status"]=="skipped"
    assert persisted==[("Private owner chat turn completed","private_chat_turn")]
