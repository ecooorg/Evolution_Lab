from aether.skills import repo_inspector


def test_repo_inspector_indexes_nested_paths_and_skips_symlink_cycles(
    monkeypatch, tmp_path
):
    graph = {"nodes": [], "hyperedges": []}
    monkeypatch.setattr(repo_inspector, "load_graph", lambda: graph)
    monkeypatch.setattr(repo_inspector, "save_graph", lambda value: None)

    source = tmp_path / "src"
    paths = [
        "root.ts",
        "nested/index.ts",
        "nested/deep/value.ts",
        "alpha/shared.ts",
        "beta/shared.ts",
    ]
    for relative in paths:
        file = source / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("export const value = 1;\\n", encoding="utf-8")

    (source / "nested/deep/cycle").symlink_to(source, target_is_directory=True)
    outside = tmp_path / "outside.ts"
    outside.write_text("export const outside = true;\\n", encoding="utf-8")
    (source / "escaped.ts").symlink_to(outside)

    result = repo_inspector.inspect_repository(source)
    ids = {node["id"] for node in graph["nodes"]}
    assert result["total"] == len(paths)
    assert result["indexed"] == len(paths)
    assert "module:nested/deep/value.ts" in ids
    assert "module:alpha/shared.ts" in ids
    assert "module:beta/shared.ts" in ids
    assert "module:escaped.ts" not in ids
