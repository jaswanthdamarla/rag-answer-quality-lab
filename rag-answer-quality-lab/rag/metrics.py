"""Evaluation metrics.

Retrieval (needs gold labels)
  hit@k        a chunk from any gold document is in the top k
  recall@k     fraction of gold documents present in the top k (matters for multi-document questions)
  evidence@k   every gold evidence string appears *inside a single retrieved chunk* in the top k
               (stricter than hit@k: it fails when chunking cuts the answer in half)
  mrr          reciprocal rank of the first chunk from a gold document (top 10)

Answer quality
  faithfulness  share of the answer's claims supported by the retrieved context (no gold labels needed)
  fact_recall   share of gold facts that appear in the answer
  correct       all gold facts present and no forbidden (outdated) fact; for unanswerable questions: abstained

Faithfulness is a *lexical* proxy for entailment, not a language-model judge. A claim (one sentence of the answer)
counts as supported when some context sentence (optionally a pair of adjacent sentences)
  (1) covers at least `threshold` of the claim's content terms,
  (2) contains every number the claim states, and
  (3) agrees with the claim on negation.
eval/meta_eval.py measures how well this proxy agrees with hand labels and with deliberate corruptions.
"""
from __future__ import annotations

from dataclasses import dataclass

from .config import FAITHFULNESS_PAIRS, FAITHFULNESS_THRESHOLD
from .generate import is_abstention
from .retrieval import Hit
from .text import content_terms, contains_phrase, has_negation, numbers, split_claims, split_sentences

KS = (1, 3, 5)


# --------------------------------------------------------------------------- retrieval
def retrieval_metrics(question: dict, hits: list[Hit]) -> dict[str, float]:
    gold = set(question["gold_docs"])
    out: dict[str, float] = {}
    for k in KS:
        top = hits[:k]
        docs = {h.chunk.doc_id for h in top}
        out[f"hit@{k}"] = float(bool(gold & docs))
        out[f"recall@{k}"] = len(gold & docs) / len(gold)
        out[f"evidence@{k}"] = float(all(any(contains_phrase(h.chunk.text, ev) for h in top) for ev in question["evidence"]))
    out["mrr"] = next((1.0 / h.rank for h in hits[:10] if h.chunk.doc_id in gold), 0.0)
    return out


# --------------------------------------------------------------------------- faithfulness
@dataclass
class ClaimCheck:
    claim: str
    supported: bool
    coverage: float
    reason: str
    best_window: str


def _windows(contexts: list[str], pairs: bool = True) -> list[tuple[str, list[str]]]:
    """Every single sentence and (optionally) every adjacent sentence pair within a chunk, with the member sentences."""
    out: list[tuple[str, list[str]]] = []
    for text in contexts:
        sents = split_sentences(text)
        for i, s in enumerate(sents):
            out.append((s, [s]))
            if pairs and i + 1 < len(sents):
                out.append((s + " " + sents[i + 1], [s, sents[i + 1]]))
    return out


def check_claim(claim: str, windows: list[tuple[str, list[str]]], threshold: float) -> ClaimCheck:
    c_terms = set(content_terms(claim))
    if not c_terms:
        return ClaimCheck(claim, True, 1.0, "no content terms", "")
    c_nums = numbers(claim)
    best = (-1.0, "", [])
    for text, members in windows:
        cov = len(c_terms & set(content_terms(text))) / len(c_terms)
        if cov > best[0] or (cov == best[0] and len(text) < len(best[1])):
            best = (cov, text, members)
    cov, text, members = best
    if cov < threshold:
        return ClaimCheck(claim, False, cov, f"low term coverage ({cov:.2f} < {threshold})", text)
    missing = c_nums - numbers(text)
    if missing:
        return ClaimCheck(claim, False, cov, f"number not in context: {sorted(missing)}", text)
    anchor = max(members, key=lambda m: len(c_terms & set(content_terms(m))))
    if has_negation(claim) != has_negation(anchor):
        return ClaimCheck(claim, False, cov, "negation mismatch", text)
    return ClaimCheck(claim, True, cov, "supported", text)


def faithfulness(answer_text: str, contexts: list[str], threshold: float = FAITHFULNESS_THRESHOLD,
                 pairs: bool | None = None) -> tuple[float | None, list[ClaimCheck]]:
    """Returns (score, per-claim checks). Score is None for abstentions: there is nothing to verify."""
    if is_abstention(answer_text):
        return None, []
    claims = split_claims(answer_text)
    if not claims:
        return None, []
    windows = _windows(contexts, FAITHFULNESS_PAIRS if pairs is None else pairs)
    checks = [check_claim(c, windows, threshold) for c in claims]
    return sum(c.supported for c in checks) / len(checks), checks


# --------------------------------------------------------------------------- answer quality
def answer_metrics(question: dict, answer_text: str, abstained: bool) -> dict[str, float]:
    if not question["answerable"]:
        return {"abstained": float(abstained), "correct": float(abstained)}
    facts = question["facts"]
    found = [any(contains_phrase(answer_text, alt) for alt in alts) for alts in facts]
    fact_recall = sum(found) / len(found) if found else 1.0
    contradiction = any(any(contains_phrase(answer_text, alt) for alt in alts) for alts in question.get("forbidden", []))
    ok = (not abstained) and all(found) and not contradiction
    return {
        "abstained": float(abstained),
        "fact_recall": fact_recall,
        "contradiction": float(contradiction),
        "correct": float(ok),
    }
