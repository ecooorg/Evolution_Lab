import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from aether.comms.github_issues import authorized,parse_command,fetch_issue,publish_comment
from aether.core.loop import pulse
from aether.core.sleep_engine import sleep_cycle
from aether.core.experiment import propose_hypothesis
from aether.core.memory import load_core_memory,archival_memory_search
from aether.core.hypergraph import load_graph
from aether.core.evidence import resolve_contradiction, evidence_for_edge
from aether.core.trace_uncertainty import evaluate_claim_uncertainty, system_di
from aether.skills.structural_indexer import index_repository
from aether.storage.db import budget_snapshot,read_measurement_ledger,connect
from aether.bridge.profiles import get_profile
from aether.bridge.measurement import run_profile
from aether.bridge.controlled import run_controlled_suite
from aether.core.planner import plan_measurements
from aether.core.retrodict import build_git_history_report

OWNER_COMMANDS = {"/status", "/sleep", "/experiment", "/graph", "/ledger", "/measure", "/coverage", "/why"}

def coverage_owner_response(report):
    """Serialize only aggregate coverage metadata for the private Owner Console."""
    trace = report.get("trace_uncertainty") or {}
    payload = {
        "coverage_classification": report.get("coverage_classification", {}),
        "evolution_coverage": report.get("evolution_coverage", {}),
        "stale_nodes": report.get("stale_nodes", 0),
        "stale_edges": report.get("stale_edges", 0),
        "open_contradictions": report.get("open_contradictions", 0),
        "blind_modules": report.get("blind_modules", []),
        "trace_uncertainty": {
            "mean_psi": trace.get("mean_psi") if trace.get("claim_count", 0) else None,
            "undetermined_claims": trace.get("undetermined_claims", 0),
            "claims": trace.get("claim_count", 0),
        },
    }
    return "AETHER_COVERAGE@1\\n" + json.dumps(
        payload, ensure_ascii=False, sort_keys=True
    )



def status_report(query=""):
    graph=load_graph()
    return {"status":"ready","core_memory":load_core_memory(),"memory":archival_memory_search(query,5),
            "knowledge_graph":{"nodes":len(graph["nodes"]),"hyperedges":len(graph["hyperedges"])},
            "api_budget_today":budget_snapshot()}



def ledger_report(limit=20):
    """Build a bounded, read-only ledger report for CLI and owner chat."""
    bounded_limit = max(1, min(int(limit), 100))
    observations = read_measurement_ledger(bounded_limit)
    return {
        "status": "completed",
        "count": len(observations),
        "limit": bounded_limit,
        "observations": observations,
    }

def retrodict_report(request="", limit=32):
    """Return a bounded, read-only Git-history and Bayesian retrodiction report."""
    target = str(request or "").strip()
    if not target:
        return {"status": "rejected", "errors": ["why_requires_repository_relative_target"]}
    try:
        return build_git_history_report(target, limit=limit)
    except ValueError as exc:
        return {"status": "rejected", "errors": [str(exc)[:200]]}


def index_report(include_graph=False):
    """Refresh the deterministic structural index and return a bounded summary."""
    indexed = index_repository()
    report = {
        "status": "completed",
        "indexer": indexed["indexer"],
        "indexed": indexed["nodes"],
        "modules": indexed["modules"],
        "tests": indexed["tests"],
        "total": indexed["modules"] + indexed["tests"],
        "hyperedges": indexed["hyperedges"],
        "coverage": indexed["coverage"],
        "changed": indexed["changed"],
        "graph_included": bool(include_graph),
    }
    if include_graph:
        report["graph"] = indexed["graph"]
    return report



def _trace_uncertainty_reports(claims):
    """Attach bounded prior-family metadata to graph claims without changing confidence."""
    all_ids = sorted({
        evidence_id
        for claim in claims
        for evidence_id in claim.get("evidence_ids", [])
        if isinstance(evidence_id, str)
    })
    evidence_by_id = {}
    try:
        for offset in range(0, len(all_ids), 400):
            batch = evidence_for_edge(all_ids[offset:offset + 400])
            evidence_by_id.update({
                item.get("id"): item for item in batch if isinstance(item.get("id"), str)
            })
    except (OSError, ValueError, RuntimeError):
        evidence_by_id = {}

    reports = []
    for claim in claims:
        items = [
            evidence_by_id[evidence_id]
            for evidence_id in claim.get("evidence_ids", [])
            if evidence_id in evidence_by_id
        ]
        try:
            report = evaluate_claim_uncertainty(items)
        except (TypeError, ValueError):
            report = {
                "family": {}, "confidence_lo": 0.0, "confidence_hi": 0.0,
                "psi": 1.0, "di": {"lo": 0.0, "hi": 1.0},
                "undetermined": True,
            }
        reports.append({
            "confidence_lo": report.get("confidence_lo", 0.0),
            "confidence_hi": report.get("confidence_hi", 0.0),
            "psi": report.get("psi", 1.0),
            "di": report.get("di", {"lo": 0.0, "hi": 1.0}),
            "undetermined": report.get("undetermined", True),
            "prior_family": report.get("family", {}),
            "mode": "shadow",
        })
    return reports


def graph_report(query="", limit=20):
    """Return bounded graph facts with confidence, provenance and evidence references."""
    bounded_limit = max(1, min(int(limit), 100))
    graph = load_graph()
    nodes = graph.get("nodes", [])
    needle = str(query or "").strip().casefold()
    if needle:
        selected = [
            node for node in nodes
            if any(needle in str(node.get(key, "")).casefold()
                   for key in ("id", "name", "path", "type"))
        ]
    else:
        selected = list(nodes)
    selected = sorted(selected, key=lambda item: str(item.get("id", "")))[:bounded_limit]
    selected_ids = {item.get("id") for item in selected}
    edges = [
        edge for edge in graph.get("hyperedges", [])
        if (set(edge.get("sources", []) + edge.get("targets", [])) & selected_ids)
        or (needle and needle in str(edge.get("relation", "")).casefold())
    ]
    edges = sorted(edges, key=lambda item: str(item.get("id", "")))[:bounded_limit]
    claim_reports = _trace_uncertainty_reports(selected + edges)
    node_trace = claim_reports[:len(selected)]
    edge_trace = claim_reports[len(selected):]
    rendered_nodes = []
    for node, trace_report in zip(selected, node_trace):
        incident = [
            edge for edge in graph.get("hyperedges", [])
            if node.get("id") in edge.get("sources", []) + edge.get("targets", [])
        ]
        confidence = node.get("confidence")
        if confidence is None and incident:
            confidence = max(float(edge.get("confidence", 0.0)) for edge in incident)
        rendered_nodes.append({
            "id": node.get("id"),
            "type": node.get("type"),
            "name": node.get("name"),
            "path": node.get("path"),
            "confidence": confidence,
            "origin": node.get("origin", "unknown"),
            "status": node.get("status", "unknown"),
            "evidence_ids": list(node.get("evidence_ids", [])),
            "content_hash": node.get("content_hash"),
            "trace_uncertainty": trace_report,
        })
    rendered_edges = [{
        "id": edge.get("id"),
        "sources": list(edge.get("sources", [])),
        "relation": edge.get("relation"),
        "targets": list(edge.get("targets", [])),
        "confidence": float(edge.get("confidence", 0.0)),
        "origin": edge.get("origin", "unknown"),
        "status": edge.get("status", "unknown"),
        "evidence_ids": list(edge.get("evidence_ids", [])),
        "trace_uncertainty": trace_report,
    } for edge, trace_report in zip(edges, edge_trace)]
    return {
        "status": "completed",
        "query": str(query or ""),
        "total_nodes": len(nodes),
        "total_hyperedges": len(graph.get("hyperedges", [])),
        "nodes": rendered_nodes,
        "edges": rendered_edges,
        "trace_uncertainty": {
            "claims": len(claim_reports),
            "undetermined": any(item.get("undetermined") is True for item in claim_reports),
            "undetermined_claims": sum(item.get("undetermined") is True for item in claim_reports),
            "mean_psi": system_di(claim_reports).get("mean_psi", 0.0),
            "mode": "shadow",
        },
        "limit": bounded_limit,
    }




def measure_command_report(request=""):
    """Run one fixed read-only profile, bounded by a five-observation hourly quota."""
    parts = str(request or "").strip().split()
    profile_name = parts[0] if parts else "health"
    target = parts[1] if len(parts) > 1 else None
    if len(parts) > 2:
        return {"status": "rejected", "errors": ["measure_accepts_profile_and_optional_target_only"]}
    allowed = {"health", "analyzers", "source_inventory", "dependencies"}
    if profile_name not in allowed:
        return {"status": "rejected", "errors": ["profile_not_allowed_for_owner_measure_command"]}
    if target and (
        target.startswith("/") or "\\" in target
        or any(part in {"", ".", ".."} for part in target.split("/"))
    ):
        return {"status": "rejected", "errors": ["invalid_relative_target"]}
    try:
        profile = get_profile(profile_name)
    except KeyError:
        return {"status": "rejected", "errors": ["unknown_profile"]}
    if profile.mode != "read-only" or profile.timeout_seconds > 60:
        return {"status": "rejected", "errors": ["profile_exceeds_read_only_measurement_policy"]}
    now = datetime.now(timezone.utc)
    recent = read_measurement_ledger(100)
    recent_count = 0
    for item in recent:
        try:
            started = datetime.fromisoformat(str(item.get("started_at", "")).replace("Z", "+00:00"))
            if started.tzinfo is None:
                started = started.replace(tzinfo=timezone.utc)
            if now - started.astimezone(timezone.utc) <= timedelta(hours=1):
                recent_count += 1
        except (TypeError, ValueError):
            continue
    if recent_count >= 5:
        return {"status": "rate_limited", "limit": 5, "window_minutes": 60,
                "recent_observations": recent_count}
    result = run_profile(profile_name, target=target)
    result["measurement_class"] = "measured"
    result["rate_limit"] = {"limit": 5, "window_minutes": 60,
                            "recent_observations_before_run": recent_count}
    return result


def coverage_report(limit=20):
    """Summarize evidence-backed graph coverage with explicit provenance categories."""
    bounded_limit = max(1, min(int(limit), 100))
    graph = load_graph()
    nodes = graph.get("nodes", [])
    edges = graph.get("hyperedges", [])
    modules = [node for node in nodes if node.get("type") == "module"]
    tested_ids = {source for edge in edges if edge.get("relation") == "tested_by"
                  and edge.get("status", "active") == "active" and edge.get("evidence_ids")
                  for source in edge.get("sources", [])}
    exercised_ids = {source for edge in edges if edge.get("relation") == "exercised_by"
                      and edge.get("status", "active") == "active" and edge.get("evidence_ids")
                      for source in edge.get("sources", [])}
    evolution_modules = [node for node in modules if node.get("path", "").rsplit("/", 1)[-1].startswith(("analysis-", "benchmark-", "providers-"))]
    evolution_direct = sum(node.get("id") in tested_ids for node in evolution_modules)
    evolution_transitive = sum(node.get("id") not in tested_ids and node.get("id") in exercised_ids for node in evolution_modules)
    evolution_uncovered = len(evolution_modules) - evolution_direct - evolution_transitive
    evolution_weighted = (evolution_direct + 0.5 * evolution_transitive) / max(1, len(evolution_modules))
    blind = sorted(
        modules,
        key=lambda node: (
            bool(node.get("evidence_ids")),
            node.get("id", ""),
        ),
    )[:bounded_limit]
    claim_reports = _trace_uncertainty_reports(nodes + edges)
    trace_summary = system_di(claim_reports)
    observations = read_measurement_ledger(100)
    with connect() as db:
        contradictions = db.execute(
            "SELECT COUNT(*) AS n FROM contradictions WHERE status='open'"
        ).fetchone()["n"]
        evidence_counts = {
            row["class"]: row["n"]
            for row in db.execute(
                "SELECT class,COUNT(*) AS n FROM evidence GROUP BY class"
            ).fetchall()
        }
    return {
        "status": "completed",
        "coverage_classification": {
            "measured": {
                "nodes": sum(node.get("origin") == "measured" for node in nodes),
                "edges": sum(edge.get("origin") == "measured" for edge in edges),
                "observations": len(observations),
            },
            "derived": {
                "nodes": sum(node.get("origin") == "structural" for node in nodes),
                "edges": sum(edge.get("origin") == "structural" for edge in edges),
            },
            "hypothesis": {
                "nodes": sum(node.get("origin") == "hypothesis" for node in nodes),
                "edges": sum(edge.get("origin") == "hypothesis" for edge in edges),
            },
        },
        "modules": len(modules),
        "structural_e1_backed": sum(
            node.get("origin") == "structural" and bool(node.get("evidence_ids"))
            for node in modules
        ),
        "modules_with_test_evidence": len(set(node.get("id") for node in modules) & tested_ids),
        "modules_with_transitive_test_coverage": len((set(node.get("id") for node in modules) - tested_ids) & exercised_ids),
        "evolution_coverage": {"eligible_modules": len(evolution_modules), "directly_tested": evolution_direct,
            "transitively_exercised": evolution_transitive, "uncovered": evolution_uncovered,
            "weighted_coverage": round(evolution_weighted, 6), "a3_target": 0.90,
            "a3_ready": evolution_weighted >= 0.90, "mutation_score": None, "mutation_score_status": "not_measured"},
        "stale_nodes": sum(node.get("status") == "stale" for node in nodes),
        "stale_edges": sum(edge.get("status") == "stale" for edge in edges),
        "open_contradictions": int(contradictions),
        "evidence_by_class": evidence_counts,
        "blind_modules": [
            {"id": node.get("id"), "path": node.get("path"),
             "evidence_count": len(node.get("evidence_ids", [])),
             "origin": node.get("origin", "unknown")}
            for node in blind
        ],
        "trace_uncertainty": {
            **trace_summary,
            "undetermined": any(item.get("undetermined") is True for item in claim_reports),
            "undetermined_claims": sum(item.get("undetermined") is True for item in claim_reports),
            "mode": "shadow",
        },
        "limit": bounded_limit,
    }


def main():
    parser=argparse.ArgumentParser(description="Aether cognitive kernel")
    parser.add_argument("--mode",choices=["pulse","sleep","experiment","status","measure","ledger","index","reproducibility","retrodict","launch-gates","verification-cost","trace-scorecard"],default="status")
    parser.add_argument("--issue-number",type=int)
    parser.add_argument("--stimulus",default="")
    parser.add_argument("--sender",default=os.getenv("AETHER_EVENT_SENDER",""))
    parser.add_argument("--actor",default=os.getenv("AETHER_EVENT_ACTOR",""))
    parser.add_argument("--owner",default=os.getenv("GITHUB_REPOSITORY_OWNER",""))
    parser.add_argument("--dry-run",action="store_true")
    parser.add_argument("--full",action="store_true",help="Include the complete graph snapshot in index output")
    parser.add_argument("--profile",default="")
    parser.add_argument("--target",default="",help="Repository-relative target for the selected read-only profile")
    parser.add_argument("--limit",type=int,default=20)
    parser.add_argument("--plan",action="store_true",help="Build and execute a bounded read-only measurement plan")
    parser.add_argument("--budget-runs",type=int,default=5)
    parser.add_argument("--budget-seconds",type=int,default=1200)
    parser.add_argument("--owner-message",action="store_true",help="Process an authenticated owner message without a public Issue")
    parser.add_argument("--conversation-context-file",default="",help="Private recent conversation context file")
    args=parser.parse_args()
    if args.mode == "launch-gates":
        from aether.core.launch_gates import evaluate_launch_gates
        result = evaluate_launch_gates()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.mode == "verification-cost":
        from aether.core.verification_cost import verification_cycle_cost_report
        result = verification_cycle_cost_report()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.mode == "trace-scorecard":
        from aether.core.trace_scorecard import trace_scorecard_report
        result = trace_scorecard_report()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.mode == "index":
        if args.issue_number:
            if not authorized(args.sender, args.owner, args.actor):
                result = {"status": "rejected", "errors": ["sender.login must equal repository_owner"]}
            else:
                result = {"status": "rejected", "errors": ["index_issue_commands_not_enabled"]}
        else:
            try:
                result = index_report(include_graph=args.full)
            except (OSError, ValueError, RuntimeError):
                result = {"status": "unavailable", "errors": ["structural_index_failed"]}
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result.get("status") == "completed" else 2
    if args.mode == "reproducibility":
        from aether.core.sleep_engine import g7_reproducibility_report
        result = g7_reproducibility_report()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        # A missing comparison is expected until a second independent same-SHA run exists.
        return 0
    if args.mode in {"measure","ledger"}:
        if args.issue_number:
            if not authorized(args.sender,args.owner,args.actor):
                result={"status":"rejected","errors":["sender.login must equal repository_owner"]}
            else:
                result={"status":"rejected","errors":["measure_ledger_issue_commands_not_enabled"]}
        elif args.mode=="measure":
            if args.plan:
                if args.profile or args.target:
                    result={"status":"rejected","errors":["plan_does_not_accept_profile_or_target"]}
                else:
                    try:
                        result=plan_measurements(
                            budget_runs=args.budget_runs,
                            budget_seconds=args.budget_seconds,
                            dry_run=args.dry_run,
                        )
                    except (OSError,ValueError,RuntimeError):
                        result={"status":"unavailable","errors":["measurement_plan_failed"]}
            elif not args.profile:
                result={"status":"rejected","errors":["profile_required"]}
            else:
                try:
                    profile=get_profile(args.profile)
                except KeyError:
                    result={"status":"rejected","errors":["unknown_profile"]}
                else:
                    if args.dry_run:
                        result={"status":"dry_run","executed":False,"profile":{
                            "name":profile.name,"command":profile.command,"mode":profile.mode,
                            "target_scope":profile.target_scope,"timeout_seconds":profile.timeout_seconds,
                            "max_output_bytes":profile.max_output_bytes}}
                    elif profile.mode == "controlled-exec":
                        if args.target:
                            result={"status":"rejected","errors":["controlled_profile_target_not_allowed"]}
                        else:
                            result=run_controlled_suite()
                    else:
                        result=run_profile(args.profile,target=args.target or None)
        else:
            try:
                result=ledger_report(args.limit)
            except (OSError,ValueError,RuntimeError):
                result={"status":"unavailable","errors":["ledger_read_failed"]}
        print(json.dumps(result,indent=2,ensure_ascii=False))
        return 0 if result.get("status") in {"completed","planned","dry_run"} else 2
    if args.issue_number and not authorized(args.sender,args.owner,args.actor):
        print(json.dumps({"status":"rejected","reason":"sender.login must equal repository_owner"}))
        return 2
    command,stimulus=parse_command(args.stimulus)
    if args.mode == "retrodict" and command == "/message" and not args.issue_number:
        command, stimulus = "/why", args.target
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
        if not (stimulus.strip() or command in OWNER_COMMANDS):
            welcome=(
                "Hello! I am Aether. The channel is connected. Write a message in the field below, "
                "press \"Send message\", then in the GitHub tab that opens "
                "paste the copied text into the comment field and press Comment. "
                "My reply will appear here automatically."
            )
            print(welcome)
            publish_comment(args.issue_number,"## Aether\\n\\n"+welcome,args.sender,args.owner,args.actor)
            return 0
        from aether.storage.db import connect
        with connect() as db:
            db.execute("INSERT INTO issue_conversations(issue_number,role,content) VALUES(?,?,?)",
                       (args.issue_number,"owner",args.stimulus or stimulus))
    if command=="/status" or (args.mode=="status" and command=="/message"): result=status_report(stimulus)
    elif command=="/sleep" or (args.mode=="sleep" and command=="/message"): result=sleep_cycle(args.dry_run)
    elif command=="/experiment" or (args.mode=="experiment" and command=="/message"): result=propose_hypothesis(stimulus,args.dry_run)
    elif command=="/ledger":
        parts = stimulus.strip().split(maxsplit=2)
        if parts and parts[0].casefold() == "resolve":
            if len(parts) != 3:
                result = {"status": "rejected", "errors": ["resolve_requires_id_and_reason"]}
            elif not authorized(args.sender, args.owner, args.actor):
                result = {"status": "rejected", "errors": ["owner_authorization_required"]}
            else:
                try:
                    result = resolve_contradiction(
                        int(parts[1]), parts[2], owner_authorized=True
                    )
                except (TypeError, ValueError, PermissionError):
                    result = {"status": "rejected", "errors": ["contradiction_resolution_failed"]}
        else:
            try:
                limit = int(stimulus.strip()) if stimulus.strip() else 20
                result = ledger_report(limit)
            except (TypeError, ValueError, OSError, RuntimeError):
                result = {"status":"rejected","errors":["invalid_or_unavailable_ledger_request"]}
    elif command=="/graph":
        result=graph_report(stimulus,args.limit)
    elif command=="/coverage":
        result=coverage_report(args.limit)
    elif command=="/measure":
        result=measure_command_report(stimulus)
    elif command=="/why":
        result=retrodict_report(stimulus,args.limit)
    else:
        result=pulse(stimulus,bool(args.issue_number) or args.owner_message,args.dry_run,conversation_context,private_message=args.owner_message)
    result["command"]=command
    if args.owner_message and not result.get("owner_response"):
        if command=="/status":
            graph=result.get("knowledge_graph",{})
            result["owner_response"]=f"Aether is running. Graph nodes: {graph.get('nodes',0)}; hyperedges: {graph.get('hyperedges',0)}."
        elif command=="/graph":
            result["owner_response"]=f"The graph report is ready. Nodes: {len(result.get('nodes',[]))}; hyperedges: {len(result.get('edges',[]))}."
        elif command=="/coverage":
            result["owner_response"]=coverage_owner_response(result)
        elif command=="/measure":
            observation=(result.get("observation") or {}).get("id", "none")
            result["owner_response"]=f"Read-only measurement: {result.get('status')}. Observation: {observation}."
        elif command=="/why":
            result["owner_response"]=(f"TRACE /why: commits found: {result.get('commit_count', 0)}; measurements: {result.get('measurement_count', 0)}. " + ("Attribution is not determined yet; registered benchmark results are needed." if result.get("status") == "undetermined" else f"Status: {result.get('status')}."))
        elif command=="/sleep":
            result["owner_response"]="The memory consolidation cycle is complete. Details are in the Activity section."
        elif command=="/experiment":
            result["owner_response"]="The hypothesis is prepared. No source code was changed."
        elif command=="/ledger":
            result["owner_response"]=(f"Contradiction {result.get('id')} is closed." if result.get("status") == "resolved" else f"The ledger is readable. Observations in the report: {result.get('count', 0)}.")
        elif command=="/measure":
            observation=(result.get("observation") or {}).get("id", "none")
            result["owner_response"]=f"Read-only measurement: {result.get('status')}. Observation: {observation}."
        else:
            result["owner_response"]="The command was processed."
    rendered=json.dumps(result,indent=2,ensure_ascii=False)
    print(rendered)
    if args.issue_number and not args.dry_run:
        response=result.get("owner_response")
        if not response and command=="/status":
            graph=result.get("knowledge_graph",{})
            response=(
                "Status: Aether is running.\\n"
                f"Graph nodes: {graph.get('nodes','—')}; hyperedges: {graph.get('hyperedges','—')}.\\n"
                "The /status command was executed."
            )
        if response:
            body="## Aether\\n\\n"+response
        else:
            body="## Aether · command result\\n\\n<details><summary>Technical details</summary>\\n\\n\u0060\u0060\u0060json\\n"+rendered[:6000]+"\\n\u0060\u0060\u0060\\n</details>"
        publish_comment(args.issue_number,body,args.sender,args.owner,args.actor)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
