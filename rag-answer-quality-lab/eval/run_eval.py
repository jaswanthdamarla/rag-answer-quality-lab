"""Run the experiment grid and write results/results.{md,csv,json} plus per-question records.

    python -m eval.run_eval                       # offline, extractive generator (default)
    python -m eval.run_eval --generator llm       # needs GEMINI_API_KEY / OPENAI_API_KEY / ANTHROPIC_API_KEY

For the extractive generator every configuration gets its own abstention threshold, chosen on the dev split only,
and the headline numbers are reported on the untouched test split.
"""
from __future__ import annotations

import argparse
import csv
import json
from dataclasses import replace

from eval.harness import (GRID_CHUNKERS, GRID_RETRIEVERS, default_config, evaluate_extractive, mean, run_questions,
                          summarize, wilson)
from eval.validate_dataset import load_questions, validate
from rag import config
from rag.corpus import load_corpus
from rag.pipeline import RAG, Config

COLS = [("hit@1", "Hit@1"), ("hit@3", "Hit@3"), ("hit@5", "Hit@5"), ("evidence@3", "Evid@3"), ("mrr", "MRR"),
        ("fact_recall", "Fact rec."), ("faithfulness", "Faith."), ("abstain_recall", "Abst. rec."),
        ("false_abstain", "False abst."), ("overall_acc", "Overall acc.")]


def fmt(x) -> str:
    return "-" if x is None else f"{x:.2f}"


def table(rows: list[tuple[str, dict, float | None]], first: str = "Configuration") -> list[str]:
    head = f"| {first} | " + " | ".join(h for _, h in COLS) + " | tau |"
    out = [head, "|" + "---|" * (len(COLS) + 2)]
    for label, s, tau in rows:
        out.append(f"| {label} | " + " | ".join(fmt(s[k]) for k, _ in COLS) + f" | {'-' if tau is None else f'{tau:.2f}'} |")
    return out


def split(records, name):
    return [r for r in records if r["split"] == name]


def run_cfg(cfg: Config, questions, docs, llm=None):
    if cfg.generator == "llm":
        return None, run_questions(RAG(cfg=cfg, docs=docs, llm=llm), questions)
    return evaluate_extractive(cfg, questions, docs)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generator", choices=["extractive", "llm"], default="extractive")
    ap.add_argument("--out", default=None, help="output stem inside results/ (default: results)")
    args = ap.parse_args()

    errors = validate()
    if errors:
        raise SystemExit("dataset invalid:\n" + "\n".join(errors))
    questions = load_questions()
    docs = load_corpus(config.DOCS_DIR)
    llm_mode = args.generator == "llm"
    stem = args.out or ("results_llm" if llm_mode else "results")
    base = default_config(generator=args.generator)

    grid = [replace(base, chunker=c, retriever=r) for c in GRID_CHUNKERS for r in GRID_RETRIEVERS]
    if llm_mode:  # keep API usage small: 3 configurations
        grid = [replace(base, chunker="section-120", retriever=r) for r in ("bm25", "hybrid")] + [replace(base, chunker="fixed-80-20", retriever="hybrid")]

    runs = []  # (cfg, tau, records)
    for cfg in grid:
        tau, recs = run_cfg(cfg, questions, docs)
        runs.append((cfg, tau, recs))
        print(f"ran {cfg.label()}", flush=True)

    csv_rows, json_rows = [], []
    for cfg, tau, recs in runs:
        for name in ("dev", "test"):
            s = summarize(split(recs, name))
            csv_rows.append({"config": cfg.label(), "chunker": cfg.chunker, "retriever": cfg.retriever, "k": cfg.k,
                             "split": name, "tau": tau, **s})
        json_rows.append({"config": cfg.label(), "tau": tau, "records": recs})

    default_label = base.label()
    d_cfg, d_tau, d_recs = next(r for r in runs if r[0].label() == default_label) if not llm_mode else runs[1]

    L: list[str] = [f"# Results ({args.generator} generator)", "",
                    f"Questions: {len(questions)} = {sum(q['split']=='dev' for q in questions)} dev + {sum(q['split']=='test' for q in questions)} test "
                    f"({sum(q['answerable'] for q in questions)} answerable, {sum(not q['answerable'] for q in questions)} unanswerable) over "
                    f"{len(docs)} documents. Deterministic and offline for the extractive generator.", "",
                    "Metric definitions: **Hit@k** a chunk of a gold document is in the top k; **Evid@3** every gold evidence string sits inside one "
                    "retrieved chunk in the top 3; **MRR** reciprocal rank of the first gold-document chunk; **Fact rec.** share of gold facts present in "
                    "the answer; **Faith.** share of answer claims supported by the retrieved context (mean over non-abstained answers); "
                    "**Abst. rec.** share of unanswerable questions answered with an abstention; **False abst.** share of answerable questions "
                    "wrongly abstained on; **Overall acc.** correct answers (all gold facts and no outdated fact, or a correct abstention) over all questions. "
                    "Hit/Evid/MRR/Fact rec./False abst. average over answerable questions only. `tau` is the abstention threshold chosen on dev for that row.", ""]
    for name, title in (("test", "Test split (headline)"), ("dev", "Dev split (used only to choose tau)")):
        n = [s for s in csv_rows if s["split"] == name][0]
        L += [f"## Grid: chunker x retriever, k=3 - {title}, n={n['n']} ({n['n_answerable']} answerable, {n['n_unanswerable']} unanswerable)", ""]
        L += table([(cfg.label(), summarize(split(recs, name)), tau) for cfg, tau, recs in runs]) + [""]

    # ---- default configuration deep dive
    test = split(d_recs, "test")
    s = summarize(test)
    ans_n = s["n_answerable"]
    lo, hi = wilson(s["evidence@3"] * ans_n, ans_n)
    lo2, hi2 = wilson(s["overall_acc"] * s["n"], s["n"])
    L += [f"## Default configuration `{d_cfg.label()}` (tau={fmt(d_tau)})", "",
          f"Test split 95% Wilson intervals: Evid@3 {s['evidence@3']:.2f} [{lo:.2f}, {hi:.2f}], overall accuracy {s['overall_acc']:.2f} [{lo2:.2f}, {hi2:.2f}]. "
          "With n this small, differences of less than about 0.15 between rows are within noise.", "",
          "### By question type (all 53 questions)", "", "| type | n | Hit@3 | Evid@3 | Fact rec. | Correct | Abstained |", "|---|---|---|---|---|---|---|"]
    for t in sorted({r["type"] for r in d_recs}):
        rs = [r for r in d_recs if r["type"] == t]
        a = [r for r in rs if r["answerable"]]
        L.append(f"| {t} | {len(rs)} | {fmt(mean(r['hit@3'] for r in a))} | {fmt(mean(r['evidence@3'] for r in a))} | "
                 f"{fmt(mean(r['fact_recall'] for r in a))} | {fmt(mean(r['correct'] for r in rs))} | {fmt(mean(r['abstained'] for r in rs))} |")

    # ---- ablations (extractive only)
    if not llm_mode:
        abl = [("default", d_cfg), ("k=1", replace(d_cfg, k=1)), ("k=5", replace(d_cfg, k=5)),
               ("no contextual header", replace(d_cfg, add_header=False)),
               ("exclude superseded docs", replace(d_cfg, exclude_superseded=True)),
               ("cap 2 chunks per document", replace(d_cfg, max_per_doc=2)),
               ("exclude superseded + cap 2 per doc", replace(d_cfg, exclude_superseded=True, max_per_doc=2))]
        rows, dev_rows = [], []
        for label, cfg in abl:
            tau, recs = (d_tau, d_recs) if label == "default" else run_cfg(cfg, questions, docs)
            rows.append((label, summarize(split(recs, "test")), tau))
            dev_rows.append((label, summarize(split(recs, "dev")), tau))
            if label == "exclude superseded docs":
                fixed_recs = recs
        # oracle: perfect retrieval with the default tau
        rag = RAG(cfg=d_cfg, docs=docs)
        orc = run_questions(rag, questions, tau=d_tau, oracle=True)
        orc_sum = summarize(split(orc, "test"))
        for key in ("hit@1", "hit@3", "hit@5", "evidence@3", "mrr"):
            orc_sum[key] = None  # retrieval is bypassed in the oracle row, so these columns do not apply
        rows.append(("oracle retrieval (gold chunks, ceiling)", orc_sum, d_tau))
        L += ["", "### Ablations - test split", ""] + table(rows, "Variant") + [""]
        L += ["The oracle row hands the generator the gold chunks for answerable questions. The gap between it and the default row is the loss "
              "attributable to retrieval; what remains is generator loss (sentence selection, abstention threshold, multi-fact answers).", "",
              "### Ablations - dev split", ""] + table(dev_rows, "Variant")
        (config.RESULTS_DIR / "per_question_exclude_superseded.jsonl").write_text("\n".join(json.dumps(r) for r in fixed_recs) + "\n")
        (config.RESULTS_DIR / "per_question_oracle.jsonl").write_text("\n".join(json.dumps(r) for r in orc) + "\n")

    config.RESULTS_DIR.mkdir(exist_ok=True)
    (config.RESULTS_DIR / f"{stem}.md").write_text("\n".join(L) + "\n")
    with open(config.RESULTS_DIR / f"{stem}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)
    (config.RESULTS_DIR / f"{stem}.json").write_text(json.dumps(json_rows, indent=1))
    (config.RESULTS_DIR / ("per_question_default_llm.jsonl" if llm_mode else "per_question_default.jsonl")).write_text(
        "\n".join(json.dumps(r) for r in d_recs) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
