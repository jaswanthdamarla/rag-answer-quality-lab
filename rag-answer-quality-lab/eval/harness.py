"""Shared evaluation machinery: run a pipeline configuration over the labelled questions and aggregate."""
from __future__ import annotations

import math
import statistics
from dataclasses import replace

from rag import config
from rag.generate import ExtractiveGenerator
from rag.metrics import KS, answer_metrics, faithfulness, retrieval_metrics
from rag.pipeline import RAG, Config
from rag.retrieval import Hit
from rag.text import contains_phrase

GRID_CHUNKERS = ["fixed-40-10", "fixed-80-20", "fixed-160-40", "section-120", "sent-2"]
GRID_RETRIEVERS = ["bm25", "tfidf", "lsa", "hybrid"]
TAUS = [round(0.05 * i, 2) for i in range(0, 17)]  # 0.00 .. 0.80


def score_question(q: dict, rag: RAG, hits_top: list, answer) -> dict:
    """One flat record per (question, configuration)."""
    contexts = [h.chunk.text for h in hits_top]
    rec = {
        "id": q["id"], "split": q["split"], "type": q["type"], "answerable": q["answerable"],
        "question": q["question"], "answer": answer.text, "abstained": answer.abstained,
        "retrieved": [h.chunk.chunk_id for h in hits_top], "cited": answer.citations,
        "best_coverage": answer.debug.get("best_coverage"),
    }
    if q["answerable"]:
        rec.update(retrieval_metrics(q, rag.retrieve(q["question"], 10)[:max(KS)]))
    rec.update(answer_metrics(q, answer.text, answer.abstained))
    score, checks = faithfulness(answer.text, contexts)
    rec["faithfulness"] = score
    rec["unsupported_claims"] = [{"claim": c.claim, "reason": c.reason} for c in checks if not c.supported]
    return rec


def oracle_hits(rag: RAG, q: dict, k: int) -> list[Hit]:
    """Gold chunks (those containing a gold evidence string) in corpus order: perfect retrieval, for ablation only."""
    gold = [c for c in rag.chunks if c.doc_id in q["gold_docs"] and any(contains_phrase(c.text, ev) for ev in q["evidence"])]
    return [Hit(c, 1.0, i + 1) for i, c in enumerate(gold[:k])]


def run_questions(rag: RAG, questions: list[dict], tau: float | None = None, oracle: bool = False) -> list[dict]:
    """Evaluate every question. For the extractive generator `tau` overrides the abstention threshold.
    With oracle=True answerable questions receive the gold chunks instead of retrieved ones (generator ceiling)."""
    gen = rag.generator
    if tau is not None and isinstance(gen, ExtractiveGenerator):
        gen = ExtractiveGenerator(rag.idf, tau, gen.max_sentences, gen.second_ratio, gen.rank_prior)
    out = []
    for q in questions:
        hits = oracle_hits(rag, q, rag.cfg.k) if oracle and q["answerable"] else rag.retrieve(q["question"])
        answer = gen.generate(q["question"], hits)
        out.append(score_question(q, rag, hits, answer))
    return out


def mean(values) -> float | None:
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def summarize(records: list[dict]) -> dict:
    ans = [r for r in records if r["answerable"]]
    una = [r for r in records if not r["answerable"]]
    out = {
        "n": len(records), "n_answerable": len(ans), "n_unanswerable": len(una),
        "recall@3": mean(r["recall@3"] for r in ans), "mrr": mean(r["mrr"] for r in ans),
        "fact_recall": mean(r["fact_recall"] for r in ans),
        "correct_answerable": mean(r["correct"] for r in ans),
        "abstain_recall": mean(r["abstained"] for r in una),
        "false_abstain": mean(r["abstained"] for r in ans),
        "faithfulness": mean(r["faithfulness"] for r in records),
        "overall_acc": mean(r["correct"] for r in records),
    }
    for k in KS:
        out[f"hit@{k}"] = mean(r[f"hit@{k}"] for r in ans)
        out[f"evidence@{k}"] = mean(r[f"evidence@{k}"] for r in ans)
    return out


def wilson(successes: float, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def sweep_tau(cfg: Config, questions: list[dict], docs) -> dict[float, list[dict]]:
    rag = RAG(cfg=cfg, docs=docs)
    return {t: run_questions(rag, questions, tau=t) for t in TAUS}


def choose_tau(sweep: dict[float, list[dict]]) -> float:
    """Pick tau by overall accuracy on the DEV split only; break ties with the median of the tied values."""
    scores = {t: mean(r["correct"] for r in recs if r["split"] == "dev") for t, recs in sweep.items()}
    top = max(scores.values())
    tied = sorted(t for t, s in scores.items() if abs(s - top) < 1e-9)
    return tied[len(tied) // 2]


def evaluate_extractive(cfg: Config, questions: list[dict], docs) -> tuple[float, list[dict]]:
    """Tune tau on dev for this configuration, then return (tau, records at that tau)."""
    sweep = sweep_tau(cfg, questions, docs)
    tau = choose_tau(sweep)
    return tau, sweep[tau]


def default_config(**changes) -> Config:
    return replace(Config(), **changes)
