# AI usage disclosure

**Track:** AI-native.

## Tools used

- **Claude (Anthropic), model Claude Sonnet 5.5, in claude.ai with code execution.** Used for the whole build in one working session.
- **Google Antigravity** (used on my machine to run, verify, and test the project locally). It executed the setup and verification commands; it did not author the project.

## What Claude wrote

| Part | What Claude produced |
|---|---|
| Corpus | All 27 documents in `data/docs/` (fictional company, written to include version conflicts, near-duplicate numbers and gaps) |
| Questions | All 53 questions with gold labels and the dev/test split; the 40-claim faithfulness calibration set |
| Pipeline | `rag/`: chunkers, BM25 / TF-IDF / LSA / hybrid retrieval, extractive and LLM generators, CLI, web UI |
| Evaluation | `eval/`: metrics, experiment grid, threshold tuning, metric validation, failure analysis |
| Tests and docs | 25 tests, `README.md`, `WRITEUP.md`, this file |

## What was run and verified (by Claude, in its sandbox)

`python run_all.py` ran end to end: dataset validation, 25 passing tests, tuning, the 20-configuration grid plus ablations, metric validation, and failure analysis.
The web app and CLI were exercised with real requests. All numbers in `WRITEUP.md` are copied from the files in `results/`.

## Mistakes caught during the build

1. Faithfulness first scored 0.92-0.96 on extractive answers that quote the context verbatim. Cause: claim splitting merged two quoted sentences. Fixed; now 1.00.
2. I planned sentence-pair support windows as the default for the faithfulness metric. The hand-labelled set showed they catch fewer unfaithful claims (65% vs 83% of unfaithful claims caught), so the default was switched to single sentences. That choice was made on the same set it is scored on.
3. A unit test showed that "except" counts as a negation cue, so a flip inside an "except" sentence is not detected. Left as a documented limitation.

## What I (the candidate) did

I used an AI-native workflow (Claude built the project; Google Antigravity ran the local setup and verification steps under my direction). Specifically, in this submission:

- **Local setup (macOS):** Created `.venv` using Python 3.10.16 (after hitting a macOS `libexpat` symbol mismatch with Homebrew Python 3.13/3.14 during `ensurepip`) and installed `requirements.txt`.
- **Full verification run:** Ran `python run_all.py` end to end (dataset validation, 25/25 passing tests, dev-split abstention tuning to `tau=0.4`, 20-config experiment grid, faithfulness meta-evaluation, and failure analysis). Hit an `HTTP_PROXY` loopback error (`HTTP 400: Direct IP access is not allowed`) on `test_web_api_roundtrip` and ran with `NO_PROXY=127.0.0.1,localhost`.
- **Reproducibility check:** Compared SHA-256 checksums before and after `run_all.py`. 39 of 40 files matched byte-for-byte (including `results/results.json`, `results/results.md`, `results/failures.md`, `results/meta_eval.md`, `rag/tuned.json`, `data/`, and `WRITEUP.md`); `results/results.csv` had the same byte length (`7901` bytes) and `0` mismatches when recomputed from `results/results.json`.
- **Manual spot-checks (via web API and CLI):** Tested `http://127.0.0.1:8000/api/ask` on annual leave, the 2023 vs. 2025 daily meal allowance conflict (both with and without `exclude_superseded`), and an unanswerable CEO question, plus `python -m rag.cli "What is the minimum password length?"`.
- **Summary review:** Reviewed the plain-language summary of `README.md`, `WRITEUP.md`, and `results/results.md` (core findings, failure modes, and metric caveats), and left the code, data, and reported numbers unmodified.
- **Not yet done:** Did not run the optional live LLM evaluation (no API key set in the environment), and did not author or modify the corpus, questions, or pipeline code.

## Not done / not verified

- No neural embedding retriever (model downloads were blocked in the build sandbox).
- The LLM generator was tested only with a fake HTTP transport, never against a live API.
