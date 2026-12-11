"""Run one isolated Aether evolution experiment."""

import json
from pathlib import Path

from aether_lab.agent import run_cycle
from aether_lab.gemini import propose_source


if __name__ == "__main__":
    result = run_cycle(propose_source, Path("aether-lab-output"))
    print(json.dumps(result, indent=2, sort_keys=True))
