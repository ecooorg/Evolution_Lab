"""Child process: loads the candidate under the AST policy, runs it on the given inputs and times it.

Reads one JSON object from stdin and writes one JSON object to stdout. It writes no files and has no credentials.
"""

from __future__ import annotations

import json
import sys

from . import benchmark
from . import targets
from .agent import baseline_function, load_source


def main() -> int:
    request = json.loads(sys.stdin.read())
    target = targets.get(request.get("target", targets.DEFAULT_TARGET))
    candidate = load_source(request["source"], target)
    baseline = baseline_function(target)
    inputs = {name: list(values) for name, values in request["inputs"].items()}
    outputs = {name: candidate(list(values)) for name, values in inputs.items()}
    expected = {name: baseline(list(values)) for name, values in inputs.items()}
    answer: dict = {"status": "ok", "outputs": outputs, "baseline_agrees": outputs == expected, "measurement": None}
    if request.get("measure") and answer["baseline_agrees"]:
        answer["measurement"] = benchmark.measure(baseline, candidate)
    sys.stdout.write(json.dumps(answer))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
