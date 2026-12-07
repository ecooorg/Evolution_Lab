from aether.storage.db import connect,reflect,checkpoint,recent_episodes,recent_reflections
from aether.skills.repo_inspector import inspect_repository
from aether.core.hypergraph import spreading_activation
from aether.llm.gemini_client import generate,has_api_key,reset_pulse_budget
from aether.config_loader import load_settings
from aether.core.memory import load_core_memory


def sleep_cycle(dry_run=False,experiment=False):
    reset_pulse_budget()
    with connect() as db:
        episodes=db.execute("SELECT COUNT(*) n FROM episodes").fetchone()["n"]
        reflections=db.execute("SELECT COUNT(*) n FROM reflections").fetchone()["n"]
        if not dry_run: db.execute("PRAGMA optimize")
    inspection=inspect_repository() if not dry_run else {"indexed":0,"total":0,"coverage":0.0}
    reflection_text=None
    reflection_status="skipped"
    nightly_experiment=None
    if not dry_run:
        reflect(f"Sleep consolidation indexed {inspection['total']} Reverse source files.","consolidated")
        if has_api_key():
            context={"episodes":recent_episodes(15),"reflections":recent_reflections(10)}
            prompt=("Consolidate these Aether memories. Identify durable patterns, unresolved questions and "
                    "one next research focus. Do not invent measurements or claim source changes.\n"+
                    str(context))
            try:
                reflection_text=generate(prompt,deep=True)
                if reflection_text:
                    reflect(reflection_text,"sleep_reflection")
                    reflection_status="completed"
            except Exception as exc:
                reflection_status="unavailable: "+str(exc)[:200]
        settings=load_settings()
        if settings["security"].get("evolution_enabled",False):
            focus=load_core_memory().get("active_focus",[])
            goal=focus[0] if focus else "Find one low-risk improvement in the allowlisted Reverse analysis modules."
            from aether.core.experiment import propose_hypothesis
            nightly_experiment=propose_hypothesis(goal,reset_budget=False)
        checkpoint()
    return {"status":"dry_run" if dry_run else "completed","episodes":episodes,"reflections":reflections,
            "inspection":inspection,"activation":spreading_activation([]) if not dry_run else [],
            "sleep_reflection":reflection_text,"reflection_status":reflection_status,"nightly_experiment":nightly_experiment,
            "experiment_status":"disabled_by_default" if experiment else "not_requested",
            "note":"Source evolution is disabled by default; when enabled, proposals pass isolated worktree build/test/metric gates and a guarded fast-forward push."}
