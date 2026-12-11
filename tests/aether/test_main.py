import json
import sys

from aether import main as main_module


def test_pulse_mode_does_not_call_measurement_or_ledger(monkeypatch, capsys):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("measurement/ledger handler must not run from pulse mode")

    monkeypatch.setattr(main_module, "run_profile", forbidden)
    monkeypatch.setattr(main_module, "ledger_report", forbidden)
    monkeypatch.setattr(main_module, "pulse", lambda *_args, **_kwargs: {"status": "ok"})
    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "pulse"])

    assert main_module.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "ok"
