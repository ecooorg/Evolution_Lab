import argparse
import json
import os
from pathlib import Path
from aether.comms.github_issues import authorized,parse_command,fetch_issue,publish_comment
from aether.core.loop import pulse
from aether.core.sleep_engine import sleep_cycle
from aether.core.experiment import propose_hypothesis
from aether.core.memory import load_core_memory,archival_memory_search
from aether.core.hypergraph import load_graph,spreading_activation
from aether.storage.db import budget_snapshot


def status_report(query=""):
    graph=load_graph()
    return {"status":"ready","core_memory":load_core_memory(),"memory":archival_memory_search(query,5),
            "knowledge_graph":{"nodes":len(graph["nodes"]),"hyperedges":len(graph["hyperedges"])},
            "api_budget_today":budget_snapshot()}


def main():
    parser=argparse.ArgumentParser(description="Aether cognitive kernel")
    parser.add_argument("--mode",choices=["pulse","sleep","experiment","status"],default="status")
    parser.add_argument("--issue-number",type=int)
    parser.add_argument("--stimulus",default="")
    parser.add_argument("--sender",default=os.getenv("AETHER_EVENT_SENDER",""))
    parser.add_argument("--actor",default=os.getenv("AETHER_EVENT_ACTOR",""))
    parser.add_argument("--owner",default=os.getenv("GITHUB_REPOSITORY_OWNER",""))
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--owner-message",action="store_true",help="Process an authenticated owner message without a public Issue")
    parser.add_argument("--conversation-context-file",default="",help="Private recent conversation context file")
    args=parser.parse_args()
    if args.issue_number and not authorized(args.sender,args.owner,args.actor):
        print(json.dumps({"status":"rejected","reason":"sender.login must equal repository_owner"}))
        return 2
    command,stimulus=parse_command(args.stimulus)
    issue=None
    conversation_context=""
    if args.conversation_context_file:
        conversation_context=Path(args.conversation_context_file).read_text(encoding="utf-8")[:12000]
    if args.issue_number:
        issue=fetch_issue(args.issue_number,args.sender,args.owner,args.actor)
        if not issue.get("ok"):
            print(json.dumps(issue,ensure_ascii=False))
            return 2
        comments=issue["issue"].get("comments") or []
        recent=comments[-10:]
        conversation_context="\\n".join(
            f"{item.get('author',{}).get('login','unknown')}: {item.get('body','')}"
            for item in recent
        )
        if not stimulus:
            body=issue["issue"].get("body") or ""
            owner_comments=[
                item for item in comments
                if item.get("author",{}).get("login","").casefold()==args.owner.casefold()
            ]
            latest=owner_comments[-1].get("body","") if owner_comments else ""
            command,stimulus=parse_command(latest or body)
        if not (stimulus.strip() or command in {"/status","/sleep","/experiment","/graph"}):
            welcome=(
                "Привет! Я Aether. Канал подключён. Напиши сообщение в поле ниже, "
                "нажми «Отправить сообщение», затем в открывшейся вкладке GitHub "
                "вставь скопированный текст в поле комментария и нажми Comment. "
                "Мой ответ появится здесь автоматически."
            )
            print(welcome)
            publish_comment(args.issue_number,"## Aether\\n\\n"+welcome,args.sender,args.owner,args.actor)
            return 0
        from aether.storage.db import connect
        with connect() as db:
            db.execute("INSERT INTO issue_conversations(issue_number,role,content) VALUES(?,?,?)",
                       (args.issue_number,"owner",args.stimulus or stimulus))
    if command=="/status" or args.mode=="status": result=status_report(stimulus)
    elif command=="/sleep" or args.mode=="sleep": result=sleep_cycle(args.dry_run)
    elif command=="/experiment" or args.mode=="experiment": result=propose_hypothesis(stimulus,args.dry_run)
    elif command=="/graph":
        graph=load_graph()
        terms={w.casefold() for w in stimulus.split() if len(w)>2}
        seeds=[n["id"] for n in graph["nodes"] if n["id"].casefold() in terms or n["name"].casefold() in terms]
        result={"graph":spreading_activation(seeds,persist=not args.owner_message)}
    else:
        result=pulse(stimulus,bool(args.issue_number) or args.owner_message,args.dry_run,conversation_context,private_message=args.owner_message)
    result["command"]=command
    if args.owner_message and not result.get("owner_response"):
        if command=="/status":
            graph=result.get("knowledge_graph",{})
            result["owner_response"]=f"Aether работает. Узлов графа: {graph.get('nodes',0)}; гиперрёбер: {graph.get('hyperedges',0)}."
        elif command=="/graph":
            result["owner_response"]=f"Активация графа завершена. Найдено активированных узлов: {len(result.get('graph',[]))}."
        elif command=="/sleep":
            result["owner_response"]="Цикл консолидации памяти завершён. Подробности доступны в разделе «Активность»."
        elif command=="/experiment":
            result["owner_response"]="Гипотеза подготовлена. Изменения исходного кода не применялись."
        else:
            result["owner_response"]="Команда обработана."
    rendered=json.dumps(result,indent=2,ensure_ascii=False)
    print(rendered)
    if args.issue_number and not args.dry_run:
        response=result.get("owner_response")
        if not response and command=="/status":
            graph=result.get("knowledge_graph",{})
            response=(
                "Статус: Aether работает.\\n"
                f"Узлов графа: {graph.get('nodes','—')}; гиперрёбер: {graph.get('hyperedges','—')}.\\n"
                "Команда /status выполнена."
            )
        if response:
            body="## Aether\\n\\n"+response
        else:
            body="## Aether · результат команды\\n\\n<details><summary>Технические подробности</summary>\\n\\n\u0060\u0060\u0060json\\n"+rendered[:6000]+"\\n\u0060\u0060\u0060\\n</details>"
        publish_comment(args.issue_number,body,args.sender,args.owner,args.actor)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
