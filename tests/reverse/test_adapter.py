from aether.bridge.reverse_adapter import SAFE_COMMANDS,run_reverse


def test_reverse_adapter_is_read_only():
    assert SAFE_COMMANDS=={"doctor","analyzers","--help"}
    assert run_reverse("optimize")["status"]=="rejected"
