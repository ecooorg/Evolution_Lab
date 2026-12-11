"""EV-09: deterministic mutation operators that remove file-system operations without changing results.

An operator is plain code: ``detect`` says whether the exact source shape it knows is present, ``apply`` returns
the edited text. The test lane adds the resulting candidates to the B3 pre-screen next to the model's candidates,
so they are measured by the same exact operation count and the same correctness digest and then pass every
unchanged gate (path policy, formatting, sandbox validation, T2-03, independent Critic, remote checks). Operators
never change a gate, write outside the prevalidated target, or run anything.

Seed catalog (analysis-source inventory loop): ``reuse_listed_size`` reuses the size already read by ``lstat``
instead of ``fh.stat()``; ``read_file_direct`` additionally replaces open + readFile + close by one ``readFile``.
Each operator is idempotent (a second application finds nothing) and returns None when its shape is absent.
"""
from dataclasses import dataclass
from typing import Callable, Optional

MAX_OPERATOR_CANDIDATES = 2

_SIZES_DECL = ("    const files: string[] = [];\n", "    const files: string[] = [];\n    const sizes = new Map<string, number>();\n")
_SIZES_SET = ("            bytes += st.size;\n            files.push(f);\n",
              "            bytes += st.size;\n            sizes.set(f, st.size);\n            files.push(f);\n")
_STAT_USE = ("                const st = await fh.stat();\n                if (st.size > MAX_FILE_BYTES) {\n",
             "                if ((sizes.get(f) ?? 0) > MAX_FILE_BYTES) {\n")
_OPEN_BLOCK = (
    "            const fh = await open(f, 'r');\n"
    "            let t: string;\n"
    "            try {\n"
    "                if ((sizes.get(f) ?? 0) > MAX_FILE_BYTES) {\n"
    "                    skipped++;\n"
    "                    continue;\n"
    "                }\n"
    "                t = await fh.readFile('utf8');\n"
    "            }\n"
    "            finally {\n"
    "                await fh.close();\n"
    "            }\n",
    "            if ((sizes.get(f) ?? 0) > MAX_FILE_BYTES) {\n"
    "                skipped++;\n"
    "                continue;\n"
    "            }\n"
    "            const t = await readFile(f, 'utf8');\n",
)


def _replace_once(text, old, new):
    return text.replace(old, new, 1) if text.count(old) == 1 else None


def _apply_all(text, pairs):
    for old, new in pairs:
        text = _replace_once(text, old, new)
        if text is None:
            return None
    return text


def reuse_listed_size(text):
    return _apply_all(text, (_SIZES_DECL, _SIZES_SET, _STAT_USE))


def read_file_direct(text):
    step = reuse_listed_size(text) if "sizes.get(f)" not in text else text
    if step is None:
        return None
    step = _replace_once(step, *_OPEN_BLOCK)
    if step is None:
        return None
    if "open(" not in step.replace("import", ""):  # drop the now unused import so noUnusedLocals stays quiet
        step = step.replace("import { glob, readFile, lstat, open } from 'node:fs/promises';",
                            "import { glob, readFile, lstat } from 'node:fs/promises';", 1)
    return step


@dataclass(frozen=True)
class Operator:
    id: str
    description: str
    target: str
    apply: Callable[[str], Optional[str]]


OPERATORS = (
    Operator("reuse_listed_size", "reuse the size from lstat instead of a second stat per file",
             "src/analysis-source.ts", reuse_listed_size),
    Operator("read_file_direct", "one readFile per file instead of open, stat, readFile and close",
             "src/analysis-source.ts", read_file_direct),
)


def operator_candidates(target, source_text):
    """Deterministic candidates ``[{"operator", "updated"}]`` for ``target`` (at most MAX_OPERATOR_CANDIDATES)."""
    found = []
    for operator in OPERATORS:
        if operator.target != target:
            continue
        updated = operator.apply(source_text)
        if updated is not None and updated != source_text:
            found.append({"operator": operator.id, "updated": updated})
    return found[:MAX_OPERATOR_CANDIDATES]
