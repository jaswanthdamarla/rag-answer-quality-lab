"""Evaluate the evaluator: how trustworthy is the lexical faithfulness metric?

1. Hand-labelled calibration set (data/faithfulness_calibration.jsonl): claim + context + supported/unsupported label.
   Reported per category and across thresholds, for single-sentence windows and sentence-pair windows.
2. Corruption test: take the pipeline's real, faithful answers, damage them in known ways, and measure how often
   the metric notices. Also reports the false-flag rate on the untouched answers.

Writes results/meta_eval.md. Positive class = "unfaithful" (the thing a faithfulness metric exists to catch).
"""
from __future__ import annotations

import json
import random
import re
from collections import defaultdict
from pathlib import Path

from eval.harness import default_config, run_questions
from eval.validate_dataset import load_questions
from rag import config
from rag.corpus import load_corpus
from rag.metrics import _windows, check_claim, faithfulness
PAIRS_DEFAULT = config.FAITHFULNESS_PAIRS
from rag.pipeline import RAG
from rag.text import split_sentences, strip_citations

READING = (
    "Reading: on real answers the metric catches changed numbers, flipped negations and appended or fabricated claims almost every time, and it did not "
    "flag any untouched answer. It is nearly blind to a single swapped word (a plan name, an antonym) because the replacement leaves almost all terms "
    "shared with the context, and it only catches about half of 'right number attached to the wrong subject' errors in the calibration set. In the other "
    "direction it flags faithful paraphrases that use different vocabulary. Treat it as a screen for gross hallucination and as a way to rank systems, "
    "not as proof that an answer is correct. A strong faithfulness number does not imply a correct answer: see failures.md for faithful-but-wrong answers.")
THRESHOLDS = [0.6, 0.7, 0.8, 0.9, 1.0]
CAL = config.ROOT / "data" / "faithfulness_calibration.jsonl"


def load_calibration() -> list[dict]:
    return [json.loads(line) for line in open(CAL, encoding="utf-8") if line.strip()]


def flagged(item: dict, threshold: float, pairs: bool) -> bool:
    check = check_claim(item["claim"], _windows([item["context"]], pairs), threshold)
    return not check.supported


def confusion(items, threshold, pairs):
    tp = fp = fn = tn = 0
    for it in items:
        pred, truth = flagged(it, threshold, pairs), it["label"] == 0
        tp += pred and truth
        fp += pred and not truth
        fn += (not pred) and truth
        tn += (not pred) and not truth
    return tp, fp, fn, tn


def pct(a: int, b: int) -> str:
    return "-" if b == 0 else f"{a / b:.2f}"


# --------------------------------------------------------------------------- corruptions
SWAPS = [("Enterprise", "Free"), ("Free", "Enterprise"), ("Pro", "Enterprise"), ("Tuesday", "Friday"), ("Thursday", "Monday"),
         ("Director", "VP"), ("secondary", "primary"), ("primary", "secondary"), ("monthly", "annual"), ("annual", "monthly"),
         ("increase", "decrease"), ("mandatory", "optional"), ("required", "optional")]
AUX = re.compile(r"\b(is|are|must|may|can|will|needs?)\b")
FABRICATED = "Exceptions require written approval from the CFO within 48 hours."


def swap_number(text: str) -> str | None:
    m = re.search(r"\d+(?:\.\d+)?", text)
    if not m:
        return None
    n = float(m.group())
    new = str(int(n) + 7) if n == int(n) else str(n + 7)
    return text[:m.start()] + new + text[m.end():]


def flip_negation(text: str) -> str | None:
    if re.search(r"\b(not|no|never)\b", text):
        return re.sub(r"\b(not|no|never)\b\s*", "", text, count=1)
    m = AUX.search(text)
    return text[:m.end()] + " not" + text[m.end():] if m else None


def swap_entity(text: str) -> str | None:
    for a, b in SWAPS:
        if re.search(rf"\b{a}\b", text):
            return re.sub(rf"\b{a}\b", b, text, count=1)
    return None


def corruption_test(threshold: float) -> tuple[list[str], dict]:
    questions = load_questions()
    docs = load_corpus(config.DOCS_DIR)
    rag = RAG(cfg=default_config(), docs=docs)
    recs = [r for r in run_questions(rag, questions) if r["answerable"] and not r["abstained"]]
    all_sents = [s for d in docs for _, body in d.sections for s in split_sentences(body) if len(s.split()) >= 6]
    rng = random.Random(0)
    stats: dict[str, list[int]] = defaultdict(lambda: [0, 0])  # name -> [detected, applicable]
    clean_flagged = 0
    for r in recs:
        ctx = [h.chunk.text for h in rag.retrieve(r["question"])]
        text = strip_citations(r["answer"])
        score, _ = faithfulness(text, ctx, threshold)
        clean_flagged += score is not None and score < 1.0
        ctx_join = " ".join(ctx)
        cross = rng.choice([s for s in all_sents if s not in ctx_join])
        variants = {"number changed": swap_number(text), "negation flipped": flip_negation(text),
                    "one entity word swapped": swap_entity(text), "sentence from another document appended": f"{text} {cross}",
                    "fabricated claim appended": f"{text} {FABRICATED}"}
        for name, bad in variants.items():
            if bad is None:
                continue
            s2, _ = faithfulness(bad, ctx, threshold)
            stats[name][1] += 1
            stats[name][0] += s2 is not None and s2 < 1.0
    lines = [f"Corrupted copies of the pipeline's {len(recs)} real non-abstained answers (default configuration, all questions), threshold {threshold}.",
             f"False-flag rate on the {len(recs)} untouched answers: {clean_flagged}/{len(recs)}.", "",
             "| corruption | answers it applies to | detected | detection rate |", "|---|---|---|---|"]
    for name, (hit, n) in stats.items():
        lines.append(f"| {name} | {n} | {hit} | {pct(hit, n)} |")
    return lines, {k: tuple(v) for k, v in stats.items()}


def main() -> None:
    items = load_calibration()
    n_bad = sum(i["label"] == 0 for i in items)
    L = ["# Evaluating the faithfulness metric", "",
         "The faithfulness metric is lexical (term coverage + number match + negation agreement), not an LLM or NLI judge. "
         "This file measures what it can and cannot catch. Calibration labels were written by hand before the metric was run on them; "
         f"the metric's threshold ({config.FAITHFULNESS_THRESHOLD}) was fixed in advance. I first implemented sentence-pair windows, saw below that they "
         "score worse (they let a claim borrow a number from the neighbouring sentence), and switched the default to single-sentence windows, so the "
         "default row is slightly optimistic because the choice was made on this same set.", "",
         f"## 1. Hand-labelled calibration set ({len(items)} claims: {len(items) - n_bad} supported, {n_bad} unsupported)", "",
         "Positive = unfaithful. Recall = share of unsupported claims flagged; false-flag rate = share of supported claims wrongly flagged.", "",
         "| windows | threshold | recall (unsupported caught) | precision | false-flag rate (supported flagged) | accuracy |", "|---|---|---|---|---|---|"]
    for pairs in (False, True):
        for t in THRESHOLDS:
            tp, fp, fn, tn = confusion(items, t, pairs)
            L.append(f"| {'sentence pairs' if pairs else 'single sentence'} | {t} | {pct(tp, tp + fn)} | {pct(tp, tp + fp)} | {pct(fp, fp + tn)} | {pct(tp + tn, len(items))} |")

    thr = config.FAITHFULNESS_THRESHOLD
    L += ["", f"### Per category at threshold {thr}, {'sentence-pair' if PAIRS_DEFAULT else 'single-sentence'} windows (the pipeline default)", "",
          "| category | n | label | metric correct |", "|---|---|---|---|"]
    by_cat = defaultdict(list)
    for it in items:
        by_cat[it["category"]].append(it)
    for cat, its in sorted(by_cat.items()):
        ok = sum(flagged(i, thr, PAIRS_DEFAULT) == (i["label"] == 0) for i in its)
        L.append(f"| {cat} | {len(its)} | {'supported' if its[0]['label'] else 'unsupported'} | {ok}/{len(its)} |")
    L += ["", "Misses at the default setting:", ""]
    for it in items:
        if flagged(it, thr, PAIRS_DEFAULT) != (it["label"] == 0):
            kind = "wrongly flagged (supported claim)" if it["label"] else "missed (unsupported claim)"
            L.append(f"- {it['id']} {kind}: \"{it['claim']}\"")

    corr_lines, _ = corruption_test(thr)
    L += ["", "## 2. Corruption test on real pipeline answers", ""] + corr_lines
    L += ["", READING]
    config.RESULTS_DIR.mkdir(exist_ok=True)
    Path(config.RESULTS_DIR / "meta_eval.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
