import json
from datetime import datetime, timezone

from aether.core.g5_activation import apply_g5_activation, load_g5_activation_state


OWNER_REF = "https://github.com/ecooorg/Aether_Reverse/issues/55#issuecomment-123456789"


def _settings(path, mode="shadow"):
    path.write_text(
        "grounding:\n"
        "  enabled: true\n"
        "  mode: shadow\n"
        f"  codelets: {mode}\n",
        encoding="utf-8",
    )


def _state(path, mode="shadow", owner_ref=OWNER_REF):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "mode": mode, "owner_authorization_ref": owner_ref,
        "owner_authorization_verified": owner_ref is not None, "events": [],
    }), encoding="utf-8")


def _eligible():
    return {
        "status": "passed", "iterations_required": 8, "iterations_completed": 8,
        "iterations_remaining": 0, "missing_scenarios": [],
        "run_ref": "https://github.com/ecooorg/Aether_Reverse/actions/runs/1",
    }


def test_g5_activation_requires_verifiable_owner_comment_reference(tmp_path):
    settings = tmp_path / "settings.yaml"
    journal = tmp_path / "state" / "g5_codelet_activation.json"
    _settings(settings)
    original = settings.read_text()
    _state(journal, owner_ref=None)

    result = apply_g5_activation(settings, journal, _eligible(), "run-1")

    assert result["action"] == "unauthorized"
    assert result["changed"] is False
    assert settings.read_text() == original
    assert json.loads(journal.read_text())["mode"] == "shadow"


def test_g5_activation_waits_until_soak_is_eligible(tmp_path):
    settings = tmp_path / "settings.yaml"
    journal = tmp_path / "state" / "g5_codelet_activation.json"
    _settings(settings)
    _state(journal)

    result = apply_g5_activation(settings, journal, {"status": "pending", "iterations_remaining": 1}, "run-2")

    assert result["action"] == "wait"
    assert result["changed"] is False
    assert json.loads(journal.read_text())["mode"] == "shadow"


def test_g5_activation_records_transition_and_legacy_rollback_only_in_state(tmp_path):
    settings = tmp_path / "settings.yaml"
    journal = tmp_path / "state" / "g5_codelet_activation.json"
    _settings(settings)
    _state(journal)
    original_settings = settings.read_text()
    now = datetime(2026, 12, 9, tzinfo=timezone.utc)

    activated = apply_g5_activation(settings, journal, _eligible(), "night-c", now=now, owner_authorization_verified=True)
    assert activated["action"] == "activate"
    assert activated["from"] == "shadow" and activated["to"] == "active"
    assert activated["changed"] and activated["authorized"]
    assert settings.read_text() == original_settings
    record = json.loads(journal.read_text())
    assert record["mode"] == "active"
    assert record["events"][0]["owner_authorization_ref"] == OWNER_REF
    assert record["events"][0]["rollback_mode"] == "legacy"
    assert record["events"][0]["iteration_evidence"]["iterations_completed"] == 8

    rolled_back = apply_g5_activation(settings, journal, {"eligible": False}, "failed-night")
    assert rolled_back["action"] == "rollback"
    assert json.loads(journal.read_text())["mode"] == "legacy"
    assert settings.read_text() == original_settings
    assert [event["action"] for event in json.loads(journal.read_text())["events"]] == [
        "activate", "rollback"
    ]


def test_g5_runtime_reads_state_mode_and_fails_closed_on_invalid_owner_ref(tmp_path):
    settings = tmp_path / "settings.yaml"
    journal = tmp_path / "state.json"
    _settings(settings, mode="shadow")
    _state(journal, mode="active", owner_ref="not-a-github-comment")
    state = load_g5_activation_state(settings, journal)
    assert state["mode"] == "active"
    assert state["authorized"] is False
    assert state["owner_authorization_ref"] is None



def test_owner_authorization_comment_must_exist_and_be_from_repository_owner(monkeypatch):
    import json
    from types import SimpleNamespace
    from aether.core.g5_activation import verify_owner_authorization_ref

    reference = OWNER_REF
    calls = []
    def fake_run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=0, stdout=json.dumps({
            "user": {"login": "ecooorg"},
            "body": "I authorize AETHER G5 codelet activation",
        }), stderr="")
    monkeypatch.setattr("aether.core.g5_activation.subprocess.run", fake_run)
    assert verify_owner_authorization_ref(reference, "ecooorg/Aether_Reverse", "ecooorg") is True
    assert calls and calls[0][-1] == "repos/ecooorg/Aether_Reverse/issues/comments/123456789"

    def wrong_owner(command, **kwargs):
        return SimpleNamespace(returncode=0, stdout=json.dumps({
            "user": {"login": "not-owner"},
            "body": "I authorize AETHER G5 codelet activation",
        }), stderr="")
    monkeypatch.setattr("aether.core.g5_activation.subprocess.run", wrong_owner)
    assert verify_owner_authorization_ref(reference, "ecooorg/Aether_Reverse", "ecooorg") is False



def test_g5_activation_rejects_legacy_eligible_flag_without_iteration_evidence(tmp_path):
    settings = tmp_path / "settings.yaml"
    journal = tmp_path / "state" / "g5_codelet_activation.json"
    _settings(settings)
    _state(journal)
    result = apply_g5_activation(
        settings, journal, {"eligible": True}, "legacy-unverified",
        owner_authorization_verified=True,
    )
    assert result["action"] == "wait"
    assert result["changed"] is False
