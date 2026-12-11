from aether.comms.github_issues import authorized,parse_command


def test_only_repository_owner_can_send_messages():
    assert authorized("ecooorg","ecooorg","ecooorg")
    assert not authorized("someone-else","ecooorg","someone-else")
    assert not authorized("ecooorg","ecooorg","github-actions[bot]")


def test_slash_commands_and_free_text_are_parsed():
    assert parse_command("/status")==("/status","")
    assert parse_command("/graph analysis")==("/graph","analysis")
    assert parse_command("Please inspect the build")==("/message","Please inspect the build")

 
def test_ledger_slash_command_is_recognized_and_bounded():
    assert parse_command("/ledger") == ("/ledger", "")
    assert parse_command("/ledger 12") == ("/ledger", "12")
