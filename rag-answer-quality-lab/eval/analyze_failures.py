"""Classify every wrong answer of the default configuration by root cause and write results/failures.md.

Rules are applied in order, so each failure gets exactly one cause:
  outdated_version      answer contains a figure from a superseded document (forbidden fact present)
  wrong_abstention      answerable question, system abstained  -> retrieval_miss if the evidence was not retrieved,
                        otherwise threshold_or_vocabulary (evidence retrieved, but the question's wording did not overlap enough)
  retrieval_miss        evidence not in the top-k chunks and the answer is wrong
  incomplete_multi_hop  multi-fact / multi-document question where only some facts reached the answer
  sentence_selection    evidence retrieved, but the generator quoted a different sentence
  answered_unanswerable unanswerable question that got an answer instead of an abstention
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

from eval.validate_dataset import load_questions
from rag import config


def load(name: str) -> list[dict]:
    return [json.loads(l) for l in open(config.RESULTS_DIR / name, encoding="utf-8") if l.strip()]


def classify(r: dict, q: dict) -> str | None:
    if r["correct"]:
        return None
    if not q["answerable"]:
        return "answered_unanswerable"
    if r.get("contradiction"):
        return "outdated_version"
    if r["abstained"]:
        return "wrong_abstention (retrieval_miss)" if not r["evidence@3"] else "wrong_abstention (threshold_or_vocabulary)"
    if not r["evidence@3"]:
        return "retrieval_miss"
    if q["type"] in ("multi_doc", "multi_fact") and r["fact_recall"] > 0:
        return "incomplete_multi_hop"
    return "sentence_selection"


def main() -> None:
    qs = {q["id"]: q for q in load_questions()}
    default = load("per_question_default.jsonl")
    fixed = {r["id"]: r for r in load("per_question_exclude_superseded.jsonl")}
    oracle = {r["id"]: r for r in load("per_question_oracle.jsonl")}

    fails = [(r, classify(r, qs[r["id"]])) for r in default]
    fails = [(r, c) for r, c in fails if c]
    counts = Counter(c for _, c in fails)
    faithful_wrong = [r for r in default if not r["answerable"] is False and not r["abstained"] and not r["correct"] and r["faithfulness"] == 1.0]
    answered_wrong = [r for r in default if r["answerable"] and not r["abstained"] and not r["correct"]]

    L = ["# Failure analysis (default configuration: section-120 / hybrid / k=3)", "",
         f"{len(fails)} of {len(default)} questions are wrong (dev and test combined, because this analysis is descriptive).", "",
         "| root cause | count | fixed by excluding superseded docs | fixed by perfect retrieval (oracle) |", "|---|---|---|---|"]
    for cause, n in counts.most_common():
        ids = [r["id"] for r, c in fails if c == cause]
        L.append(f"| {cause} | {n} | {sum(fixed[i]['correct'] == 1.0 for i in ids)}/{n} | {sum(oracle[i]['correct'] == 1.0 for i in ids)}/{n} |")
    L += ["", f"**Faithful but wrong:** {len(faithful_wrong)} of the {len(answered_wrong)} wrong answers that were not abstentions scored faithfulness 1.00. "
          "The answer was supported by the retrieved text; the retrieved text (or the sentence picked from it) was the wrong one. "
          "Faithfulness cannot see this, which is why retrieval hit-rate and answer correctness are reported next to it.", "",
          "## Every failure", ""]
    by_cause = defaultdict(list)
    for r, c in fails:
        by_cause[c].append(r)
    for cause, rs in sorted(by_cause.items(), key=lambda kv: -len(kv[1])):
        L += [f"### {cause} ({len(rs)})", ""]
        for r in rs:
            q = qs[r["id"]]
            gold = ", ".join(q["gold_docs"]) or "none (unanswerable)"
            ans = r["answer"].replace("\n", " ")
            L += [f"- **{r['id']}** ({q['type']}, {q['split']}): {q['question']}  ",
                  f"  gold: {gold}; retrieved: {', '.join(r['retrieved'])}  ",
                  f"  answer: {ans[:260]}{'...' if len(ans) > 260 else ''}"]
        L.append("")
    (config.RESULTS_DIR / "failures.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:22]))


if __name__ == "__main__":
    main()
