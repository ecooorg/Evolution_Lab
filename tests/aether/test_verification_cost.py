from aether.core.verification_cost import summarize_verification_cycles


def test_t0_07_cost_report_uses_only_observed_complete_cycles():
    rows = [
        {
            "status": "applied",
            "created_at": "2026-12-09T00:00:00Z",
            "pushed_sha": "a" * 40,
            "verdict_json": (
                '{"commit":"' + "a" * 40 + '","test_evolution":true,'
                '"global_evolution_enabled":false,'
                '"test_publication":{"verified":true},'
                '"test_branch_cleanup":{"verified":true},'
                '"verification_cycle":'
                '{"full_verification_cycle_seconds":300,'
                '"full_verification_cycle_wall_minutes":5.0},'
                '"remote_checks":{"checks":{'
                '"A":{"run_id":1,"conclusion":"success"},'
                '"B":{"run_id":2,"conclusion":"success"},'
                '"C":{"run_id":3,"conclusion":"success"},'
                '"D":{"run_id":4,"conclusion":"success"}}}}'
            ),
        },
        {
            "status": "proposed",
            "created_at": "2026-12-09T00:01:00Z",
            "pushed_sha": None,
            "verdict_json": '{"verification_cycle":{"full_verification_cycle_seconds":0}}',
        },
    ]
    report = summarize_verification_cycles(rows)
    assert report["status"] == "measured"
    assert report["sample_count"] == 1
    assert report["median_wall_minutes"] == 5.0
    assert report["verification_runs_per_week"] is None
    assert report["evolution_authority"] is False


def test_t0_07_does_not_substitute_synthetic_probe_or_remote_lower_bound():
    report = summarize_verification_cycles([])
    assert report["status"] == "pending_observation"
    assert report["sample_count"] == 0
    assert report["p95_wall_minutes"] is None
    assert report["verification_runs_per_week"] is None
    assert report["limitations"]



def test_t0_07_rejects_cycles_without_verified_test_branch_cleanup():
    sha = "a" * 40
    payload = {
        "commit": sha,
        "test_evolution": True,
        "global_evolution_enabled": False,
        "test_publication": {"verified": True},
        "test_branch_cleanup": {"verified": False},
        "verification_cycle": {
            "full_verification_cycle_seconds": 300,
            "full_verification_cycle_wall_minutes": 5.0,
        },
        "remote_checks": {
            "checks": {
                name: {"run_id": index, "conclusion": "success"}
                for index, name in enumerate(("A", "B", "C", "D"), 1)
            }
        },
    }
    report = summarize_verification_cycles([{
        "status": "test_candidate_unverified",
        "created_at": "2026-12-09T00:00:00Z",
        "pushed_sha": sha,
        "verdict_json": __import__("json").dumps(payload),
    }])
    assert report["status"] == "pending_observation"
    assert report["sample_count"] == 0
