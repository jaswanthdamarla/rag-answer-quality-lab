"""One command to reproduce everything:  python run_all.py   (about a minute, offline)

validate dataset -> unit tests -> tune tau on dev -> experiment grid -> faithfulness meta-eval -> failure analysis
"""
from __future__ import annotations

import subprocess
import sys

STEPS = [
    ("validate dataset", [sys.executable, "-m", "eval.validate_dataset"]),
    ("unit tests", [sys.executable, "-m", "pytest", "-q"]),
    ("tune abstention threshold on dev", [sys.executable, "-m", "eval.tune_abstain"]),
    ("experiment grid + ablations", [sys.executable, "-m", "eval.run_eval"]),
    ("evaluate the faithfulness metric", [sys.executable, "-m", "eval.meta_eval"]),
    ("failure analysis", [sys.executable, "-m", "eval.analyze_failures"]),
]

if __name__ == "__main__":
    for name, cmd in STEPS:
        print(f"\n=== {name} ===", flush=True)
        done = subprocess.run(cmd, stdout=subprocess.PIPE if name != "unit tests" else None, stderr=subprocess.STDOUT, text=True)
        if done.stdout:
            print("\n".join(done.stdout.splitlines()[-3:]))
        if done.returncode:
            print(done.stdout or "")
            sys.exit(f"step failed: {name}")
    print("\nAll done. Open results/results.md, results/failures.md and results/meta_eval.md, or run: python -m rag.app")
