import json
import sys

from aether.core.trace_scorecard import TRACE_SCORECARD_TARGETS, trace_scorecard_report
from aether.main import main


def test_zero_scorecard_lists_all_frozen_metrics_without_inventing_measurements():
    report = trace_scorecard_report()
    assert report["schema"] == "aether-trace-scorecard@1"
    assert report["status"] == "zero_baseline"
    assert [item["id"] for item in report["metrics"]] == [
        f"T-K{number}" for number in range(1, 10)
    ]
    assert len(TRACE_SCORECARD_TARGETS) == 9
    assert all(item["status"] == "not_measured" for item in report["metrics"])
    assert all(item["sample_count"] == 0 for item in report["metrics"])
    assert all(item["estimate"] is None for item in report["metrics"])
    assert all(item["confidence_interval"] is None for item in report["metrics"])
    assert report["evolution_authority"] is False
    assert report["world_mode_authorized"] is False
    assert json.dumps(report, sort_keys=True) == json.dumps(trace_scorecard_report(), sort_keys=True)


def test_trace_scorecard_cli_is_read_only(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "trace-scorecard"])
    assert main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "zero_baseline"
    assert report["evolution_authority"] is False
