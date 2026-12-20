"""Defaults for the pipeline.

TAU is the abstention threshold of the extractive generator. It is chosen on the *dev* split only by
`python -m eval.tune_abstain`, which writes rag/tuned.json. If that file is absent the fallback below is used.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "data" / "docs"
QUESTIONS = ROOT / "data" / "questions.jsonl"
RESULTS_DIR = ROOT / "results"

FALLBACK_TAU = 0.45
FAITHFULNESS_THRESHOLD = 0.8  # fixed a priori; eval/meta_eval.py shows the sensitivity sweep
FAITHFULNESS_PAIRS = False  # single-sentence support windows; chosen AFTER seeing eval/meta_eval.py (pairs scored worse)


def load_tau() -> float:
    path = Path(__file__).with_name("tuned.json")
    if path.exists():
        return float(json.loads(path.read_text())["tau"])
    return FALLBACK_TAU


DEFAULT_CHUNKER = "section-120"
DEFAULT_RETRIEVER = "hybrid"
DEFAULT_K = 3
