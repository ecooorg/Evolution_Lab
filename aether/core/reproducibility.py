"""Deterministic, privacy-preserving comparison of independent same-SHA runs."""
import re

SHA40 = re.compile(r"^[0-9a-f]{40}$")
GRAPH_FIELDS = (
    "nodes", "hyperedges", "e1_backed_nodes", "e1_backed_edges",
    "invariants_valid", "confidence_discrepancies",
)


def _valid_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _normalize_run(run):
    if not isinstance(run, dict):
        return None, ["run_not_object"]
    errors = []
    run_id = str(run.get("run_id", ""))
    repo_sha = str(run.get("repo_sha", "")).lower()
    fingerprint = str(run.get("code_fingerprint", "")).lower()
    host = str(run.get("host_class", ""))
    if not run_id:
        errors.append("run_id_missing")
    if not SHA40.fullmatch(repo_sha):
        errors.append("repo_sha_invalid")
    if not SHA40.fullmatch(fingerprint):
        errors.append("code_fingerprint_invalid")
    if not host:
        errors.append("host_class_missing")

    graph = run.get("graph")
    if not isinstance(graph, dict):
        errors.append("graph_missing")
        graph = {}
    normalized_graph = {}
    for field in GRAPH_FIELDS:
        value = graph.get(field)
        if field == "invariants_valid":
            if not isinstance(value, bool):
                errors.append("graph_invariants_valid_invalid")
            normalized_graph[field] = value
        elif not _valid_count(value):
            errors.append("graph_" + field + "_invalid")
            normalized_graph[field] = None
        else:
            normalized_graph[field] = value

    observations = run.get("observations")
    normalized_observations = []
    if not isinstance(observations, list) or not observations:
        errors.append("observations_missing")
        observations = []
    seen_profiles = set()
    for item in observations:
        if not isinstance(item, dict):
            errors.append("observation_invalid")
            continue
        profile = str(item.get("profile", ""))
        status = str(item.get("status", ""))
        digest = str(item.get("payload_digest", ""))
        complete = item.get("coverage_complete")
        if not profile or profile in seen_profiles:
            errors.append("observation_profile_invalid_or_duplicate")
        seen_profiles.add(profile)
        if not status:
            errors.append("observation_status_missing")
        if not digest:
            errors.append("observation_payload_digest_missing")
        if not isinstance(complete, bool):
            errors.append("observation_coverage_complete_invalid")
        normalized_observations.append({
            "profile": profile,
            "status": status,
            "payload_digest": digest,
            "coverage_complete": complete,
        })
    normalized_observations.sort(key=lambda item: item["profile"])
    if errors:
        return None, sorted(set(errors))
    return {
        "run_id": run_id,
        "repo_sha": repo_sha,
        "code_fingerprint": fingerprint,
        "host_class": host,
        "graph": normalized_graph,
        "observations": normalized_observations,
    }, []


def _differences(left, right):
    result = []
    for field in GRAPH_FIELDS:
        if left["graph"][field] != right["graph"][field]:
            result.append("graph." + field)
    left_observations = {item["profile"]: item for item in left["observations"]}
    right_observations = {item["profile"]: item for item in right["observations"]}
    if set(left_observations) != set(right_observations):
        result.append("observations.profiles")
    for profile in sorted(set(left_observations) & set(right_observations)):
        for field in ("status", "payload_digest", "coverage_complete"):
            if left_observations[profile][field] != right_observations[profile][field]:
                result.append(f"observations.{profile}.{field}")
    return result


def compare_reproducibility_runs(first, second):
    """Compare stable evidence only; wall-clock timings and private content are excluded."""
    left, left_errors = _normalize_run(first)
    right, right_errors = _normalize_run(second)
    if left_errors or right_errors:
        return {
            "status": "undetermined",
            "errors": {"first": left_errors, "second": right_errors},
            "differences": [],
            "timings_compared": False,
            "evolution_authority": False,
        }
    if left["run_id"] == right["run_id"]:
        return {
            "status": "undetermined",
            "errors": {"first": [], "second": ["runs_not_independent"]},
            "differences": [],
            "timings_compared": False,
            "evolution_authority": False,
        }
    if any(left[key] != right[key] for key in ("repo_sha", "code_fingerprint", "host_class")):
        return {
            "status": "incomparable",
            "errors": {"first": [], "second": []},
            "differences": ["identity.repo_sha_or_fingerprint_or_host"],
            "timings_compared": False,
            "evolution_authority": False,
        }
    differences = _differences(left, right)
    complete = (
        left["graph"]["invariants_valid"] is True
        and right["graph"]["invariants_valid"] is True
        and all(item["status"] == "completed" and item["coverage_complete"]
                for item in left["observations"] + right["observations"])
    )
    if not complete:
        status = "undetermined"
    else:
        status = "reproducible" if not differences else "non_reproducible"
    return {
        "status": status,
        "errors": {"first": [], "second": []},
        "differences": differences,
        "timings_compared": False,
        "evolution_authority": False,
    }
