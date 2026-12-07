import fnmatch
from pathlib import PurePosixPath


def path_decision(path,settings):
    normalized=str(PurePosixPath(path)).removeprefix("./")
    for prefix in settings["security"]["protected_paths"]:
        prefix=prefix.rstrip("/")
        if normalized==prefix or normalized.startswith(prefix+"/"):
            return False,f"protected path: {prefix}"
    if normalized.startswith(".github/workflows/"):
        return False,"all GitHub workflow files are protected"
    if not any(fnmatch.fnmatch(normalized,p) for p in settings["security"]["allowed_evolution_paths"]):
        return False,"outside allowed_evolution_paths"
    return True,"allowlisted"


def mental_simulation(hypothesis,settings,reflections=None):
    allowed,reason=path_decision(hypothesis.target_component,settings)
    prior=[str(x.get("content","")).lower() for x in (reflections or [])]
    overlap=sum(any(risk.lower() in old for old in prior) for risk in hypothesis.risk_factors if risk.strip())
    score=(.9 if allowed else 0)-min(.4,overlap*.15)
    if not hypothesis.expected_effect.strip(): score-=.3
    return {"approved":bool(allowed and score>=.7),"approval_score":max(0,min(1,score)),
            "path_check":reason,"matched_prior_failures":overlap,
            "simulation":"Static counterfactual risk scan only; no files changed."}
