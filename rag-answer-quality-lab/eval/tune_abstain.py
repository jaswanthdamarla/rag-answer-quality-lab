"""Choose the extractive generator's abstention threshold (tau) on the DEV split only.

Writes rag/tuned.json (used by the CLI and web app) and results/tune_abstain.md, which shows the whole sweep on both
splits so the sensitivity is visible and the dev choice can be checked against the untouched test split.
"""
from __future__ import annotations

import json
from pathlib import Path

from eval.harness import choose_tau, default_config, mean, summarize, sweep_tau
from eval.validate_dataset import load_questions
from rag import config
from rag.corpus import load_corpus


def main() -> None:
    questions = load_questions()
    docs = load_corpus(config.DOCS_DIR)
    cfg = default_config()
    sweep = sweep_tau(cfg, questions, docs)
    tau = choose_tau(sweep)
    Path(__file__).resolve().parent.parent.joinpath("rag", "tuned.json").write_text(json.dumps({"tau": tau}) + "\n")

    lines = [f"# Abstention threshold sweep ({cfg.label()})", "",
             f"Chosen on the dev split only: tau = {tau} (highest dev accuracy; ties broken by the median).", "",
             "| tau | dev acc | dev abstain recall | dev false abstain | test acc | test abstain recall | test false abstain |",
             "|---|---|---|---|---|---|---|"]
    for t, recs in sweep.items():
        dev = summarize([r for r in recs if r["split"] == "dev"])
        test = summarize([r for r in recs if r["split"] == "test"])
        mark = " **<- chosen**" if t == tau else ""
        lines.append(f"| {t:.2f}{mark} | {dev['overall_acc']:.2f} | {dev['abstain_recall']:.2f} | {dev['false_abstain']:.2f} | "
                     f"{test['overall_acc']:.2f} | {test['abstain_recall']:.2f} | {test['false_abstain']:.2f} |")
    lines += ["", f"dev n = {sum(r['split'] == 'dev' for r in sweep[tau])}, test n = {sum(r['split'] == 'test' for r in sweep[tau])}. "
              "Dev has only 2 unanswerable questions, so the abstention side of the dev choice is weakly constrained."]
    config.RESULTS_DIR.mkdir(exist_ok=True)
    (config.RESULTS_DIR / "tune_abstain.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote rag/tuned.json with tau={tau}")


if __name__ == "__main__":
    main()
