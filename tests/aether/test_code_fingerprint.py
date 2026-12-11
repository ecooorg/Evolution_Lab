from aether.bridge.measurement import code_fingerprint


def test_code_fingerprint_ignores_nightly_state_but_tracks_source(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "aether" / "memory").mkdir(parents=True)
    (tmp_path / "package.json").write_text('{"version":"1"}', encoding="utf-8")
    source = tmp_path / "src" / "main.ts"
    source.write_text("export const value = 1;", encoding="utf-8")
    first = code_fingerprint(tmp_path)

    (tmp_path / "aether" / "memory" / "memory.db").write_bytes(b"nightly ledger")
    (tmp_path / "aether" / "memory" / "knowledge_graph.json").write_text("{}", encoding="utf-8")
    assert code_fingerprint(tmp_path) == first

    source.write_text("export const value = 2;", encoding="utf-8")
    assert code_fingerprint(tmp_path) != first
