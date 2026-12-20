"""Sanity-check the corpus and the labelled questions so a typo cannot silently corrupt a metric.

Checks: >= 20 documents, unique question ids, every gold doc exists, every evidence string occurs verbatim in a gold
document, every fact/forbidden list is well formed, splits are dev/test, unanswerable questions carry no labels.
"""
from __future__ import annotations

import json
import sys
from collections import Counter

from rag import config
from rag.corpus import load_corpus
from rag.text import contains_phrase


def load_questions(path=config.QUESTIONS) -> list[dict]:
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def validate() -> list[str]:
    errors: list[str] = []
    docs = {d.doc_id: d for d in load_corpus(config.DOCS_DIR)}
    if len(docs) < 20:
        errors.append(f"need at least 20 documents, found {len(docs)}")
    questions = load_questions()
    ids = [q["id"] for q in questions]
    errors += [f"duplicate question id {i}" for i, n in Counter(ids).items() if n > 1]
    for q in questions:
        qid = q["id"]
        if q["split"] not in ("dev", "test"):
            errors.append(f"{qid}: split must be dev or test")
        if not q["answerable"]:
            if q["gold_docs"] or q["evidence"] or q["facts"]:
                errors.append(f"{qid}: unanswerable question must not have gold labels")
            continue
        if not q["gold_docs"] or not q["evidence"] or not q["facts"]:
            errors.append(f"{qid}: answerable question needs gold_docs, evidence and facts")
        for d in q["gold_docs"]:
            if d not in docs:
                errors.append(f"{qid}: unknown gold doc {d}")
        gold_text = " ".join(docs[d].full_text for d in q["gold_docs"] if d in docs)
        for ev in q["evidence"]:
            if not contains_phrase(gold_text, ev):
                errors.append(f"{qid}: evidence not found in gold docs: {ev!r}")
        if not all(isinstance(alts, list) and alts for alts in q["facts"] + q.get("forbidden", [])):
            errors.append(f"{qid}: facts/forbidden must be lists of non-empty alternative lists")
        for alts in q["facts"]:
            if not any(contains_phrase(gold_text, a) for a in alts):
                errors.append(f"{qid}: no alternative of fact {alts} occurs in the gold docs")
    return errors


def main() -> int:
    errors = validate()
    qs = load_questions()
    print(f"{len(load_corpus(config.DOCS_DIR))} documents, {len(qs)} questions "
          f"({dict(Counter(q['split'] for q in qs))}, {dict(Counter(q['type'] for q in qs))})")
    if errors:
        print("\n".join(f"ERROR: {e}" for e in errors))
        return 1
    print("dataset OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
