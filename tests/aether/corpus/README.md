# Aether deterministic measurement corpus v0

This directory is a fixed, tiny, non-secret corpus for Reverse source, dependency and
binary-header profiles.

- `mini-project/` contains nested TypeScript/JavaScript fixtures and a package manifest.
- `bench/` contains deterministic startup, CPU and temporary-file I/O scripts. They
  are data fixtures only; execution is reserved for the controlled Docker runner.
- `build_corpus.py` generates minimal ELF, PE32+ and Mach-O 64-bit headers under
  `generated/`. The generated binaries are intentionally not committed.
- `expected/` contains the reviewed SHA-256 manifest and mini-project tree digest.

Run `python tests/aether/corpus/build_corpus.py` to materialize the binary fixtures.
Only update expected hashes when the fixture itself is deliberately changed and the
GROUND decision journal records the reason. Evolution must never modify this corpus.
