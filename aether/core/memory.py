import json
from pathlib import Path
from aether.storage.db import remember,recall
from aether.config_loader import load_settings

ROOT=Path(__file__).resolve().parents[2]
WORKSPACE=Path(__import__("os").getenv("AETHER_WORKSPACE_PATH", str(ROOT/"aether/state/workspace.json")))
SECTIONS={"persona","owner_context","active_focus"}


def load_core_memory():
    return json.loads(WORKSPACE.read_text(encoding="utf-8"))


def _save(data):
    limit=int(load_settings()["runtime"]["workspace_token_limit"])*4
    serialized=json.dumps(data,ensure_ascii=False)
    if len(serialized)>limit:
        raise ValueError("CoreMemory exceeds configured approximate token limit")
    WORKSPACE.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


def core_memory_append(section,content):
    if section not in SECTIONS: raise ValueError("Unknown CoreMemory section")
    data=load_core_memory()
    if section=="active_focus": data[section]=(data.get(section,[])+[content])[-3:]
    else: data[section]=(data.get(section,"")+"\n"+content).strip()
    _save(data)
    remember(content,"core_memory")
    return data


def core_memory_replace(section,old_text,new_text):
    if section not in {"persona","owner_context"}: raise ValueError("Section cannot be replaced")
    data=load_core_memory()
    if old_text not in data.get(section,""): raise ValueError("old_text not found")
    data[section]=data[section].replace(old_text,new_text,1)
    _save(data)
    remember("CoreMemory revised: "+new_text,"core_memory")
    return data


def archival_memory_search(query,limit=10):
    return recall(query,limit)


def apply_memory_actions(actions):
    results=[]
    if not isinstance(actions,list):
        return results
    for item in actions[:5]:
        if not isinstance(item,dict):
            results.append({"status":"rejected","reason":"action must be an object"})
            continue
        action=item.get("action")
        section=item.get("section")
        try:
            if action=="append" and section in {"owner_context","active_focus"}:
                content=str(item.get("content","")).strip()
                if not content or len(content)>1000:
                    raise ValueError("memory append must contain 1..1000 characters")
                core_memory_append(section,content)
                results.append({"action":action,"section":section,"status":"applied"})
            elif action=="replace" and section=="owner_context":
                old_text=str(item.get("old_text",""))
                new_text=str(item.get("new_text","")).strip()
                if not old_text or not new_text or len(new_text)>1000:
                    raise ValueError("memory replacement requires old_text and 1..1000 new characters")
                core_memory_replace(section,old_text,new_text)
                results.append({"action":action,"section":section,"status":"applied"})
            else:
                results.append({"action":action,"section":section,"status":"rejected"})
        except (ValueError,OSError) as exc:
            results.append({"action":action,"section":section,"status":"rejected","reason":str(exc)})
    return results
