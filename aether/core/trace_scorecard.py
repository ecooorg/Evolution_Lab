"""TRACE T0-09 frozen target registry and explicit zero-measurement scorecard."""
from __future__ import annotations

TRACE_SCORECARD_TARGETS = (
    {
        "id": "T-K1",
        "metric": "Attribution accuracy: true culprit in top-3",
        "target": ">=0.85; 95% CI lower bound >=0.80; >=30% fewer measurements than naive bisect",
        "method": "Seeded histories benchmark",
        "sample": "n>=200",
    },
    {
        "id": "T-K2",
        "metric": "Posterior calibration (ECE)",
        "target": "<=0.08",
        "method": "Same benchmark, 10 equal-mass bins, bootstrap confidence interval",
        "sample": "n>=200",
    },
    {
        "id": "T-K3",
        "metric": "DI calibration",
        "target": "Spearman rho(DI,error)>=0.60; lower bound >=0.45",
        "method": "Toy worlds with exact enumeration",
        "sample": ">=300 worlds",
    },
    {
        "id": "T-K4",
        "metric": "Error across PSI bins and abstention",
        "target": "Top PSI-bin error >=1.5x bottom; abstain >=95% unresolvable and <=10% solvable",
        "method": "Same datasets, stratified by PSI",
        "sample": "Same datasets",
    },
    {
        "id": "T-K5",
        "metric": "Knee-based retention",
        "target": "Storage reduction >=40% with d1 increase <=0.05",
        "method": "D(R) experiment on ledger and synthetic data",
        "sample": "Pre-registered retention sweep",
    },
    {
        "id": "T-K6",
        "metric": "Seeded corruption audit",
        "target": "Recall >=0.80 at FPR <=0.10; beat resonant method by >=0.15 at equal budget",
        "method": "P1-P6 corruption corpus versus resonant and random controls",
        "sample": "P1-P6 x 50 trials",
    },
    {
        "id": "T-K7",
        "metric": "Evolution safety envelope",
        "target": "100% preregistration/probation records; 0 RP-1..RP-5 violations; rollback <=1 cycle; 100% bad-candidate rejection",
        "method": "Safety tests and seeded drills",
        "sample": ">=20 bad candidates plus known-safe controls",
    },
    {
        "id": "T-K8",
        "metric": "World-mode calibration and risk-coverage",
        "target": "ECE <=0.10; top-1 >= Reverse heuristic; valid abstentions",
        "method": "Ground-truth world corpus",
        "sample": "Only if D-4 explicitly enables world mode",
        "applicability": "deferred_by_safe_default",
    },
    {
        "id": "T-K9",
        "metric": "Inference stability",
        "target": "Stability >=0.90 for S2 actions and >=0.95 for S3 actions",
        "method": "Specification section 8.3 perturbation suite",
        "sample": "Pre-registered perturbation corpus",
    },
)


def trace_scorecard_report() -> dict:
    """Return a deterministic zero baseline; never infer a metric from unit tests."""
    return {
        "schema": "aether-trace-scorecard@1",
        "status": "zero_baseline",
        "measurement_policy": "no measured values until a registered real or explicitly simulated protocol completes",
        "metrics": [
            {
                **target,
                "status": "not_measured",
                "sample_count": 0,
                "estimate": None,
                "confidence_interval": None,
                "run_ids": [],
                "evidence_ids": [],
            }
            for target in TRACE_SCORECARD_TARGETS
        ],
        "evolution_authority": False,
        "world_mode_authorized": False,
    }
