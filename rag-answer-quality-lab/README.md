# RAG Answer Quality Lab

A small retrieval-augmented Q&A system over **27 documents**, plus an evaluation harness that measures **retrieval hit-rate**,
**answer faithfulness** and **answer correctness**, and explains where the system fails and why.

Everything runs **offline with no API key** (Python, numpy, scikit-learn). An optional LLM generator (Gemini, OpenAI or Anthropic) is included.

| Deliverable | Where |
|---|---|
| RAG Q&A (CLI and web UI) | `rag/`, run steps below |
| Eval script + results table | `python -m eval.run_eval` -> [`results/results.md`](results/results.md), `results.csv` |
| One-page write-up of what failed and why | [`WRITEUP.md`](WRITEUP.md), detail in [`results/failures.md`](results/failures.md) |
| Evidence the metrics themselves can be trusted | [`results/meta_eval.md`](results/meta_eval.md) |
| Which AI tools wrote what | [`AI_USAGE.md`](AI_USAGE.md) |

## Run it

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python run_all.py                    # ~1 minute: validate data, 25 tests, tune, full eval, meta-eval, failure analysis
python -m rag.app                    # web UI at http://127.0.0.1:8000
python -m rag.cli "How many days of annual leave do I get?"
```

Individual steps: `python -m eval.validate_dataset`, `pytest -q`, `python -m eval.tune_abstain`, `python -m eval.run_eval`,
`python -m eval.meta_eval`, `python -m eval.analyze_failures`. Results are deterministic, so rerunning reproduces the committed files.

## The corpus and the questions

`data/docs/` holds 27 short handbook documents for a **fictional** observability company ("Tidewell"): HR, finance, security, SRE, API and billing policies.
A fictional corpus means no model can answer from memory, so a correct answer must have come from retrieval. It deliberately includes traps:

- **Superseded versions**: `travel-policy-2023` (marked SUPERSEDED) contradicts `travel-policy-2025`.
- **Near-duplicate numbers**: "within 30 days" appears in five documents; plan tiers share sentences.
- **Multi-document questions** (e.g. "who approves a $12,000 tool and how many quotes?").
- **Unanswerable questions** (SAML SSO, the CEO's name, ...) where the right answer is to abstain.

`data/questions.jsonl` has 53 labelled questions: gold documents, verbatim evidence strings, accepted answer facts, forbidden (outdated) facts, and a **dev/test split**
(16/37). `eval/validate_dataset.py` fails loudly if any label does not match the documents.

## How it works

1. **Chunking** (`rag/corpus.py`): `fixed-W-O` word windows, `section-W` heading-aware, `sent-N` sentence windows.
2. **Retrieval** (`rag/retrieval.py`): `bm25`, `tfidf`, `lsa` (TF-IDF + SVD, the "semantic" baseline) and `hybrid` (reciprocal rank fusion of bm25 and lsa). Optional contextual headers, superseded-document filter and per-document cap.
3. **Generation** (`rag/generate.py`): the default **extractive** generator quotes the best-matching sentences and abstains when the question is poorly covered.
   It is faithful by construction, which isolates retrieval quality and lets the harness run without credentials. `LLMGenerator` is the optional abstractive alternative.
4. **Metrics** (`rag/metrics.py`): hit@k, recall@k, evidence@k, MRR; faithfulness (claim-level support against retrieved context); fact recall; strict correctness (all facts present, no outdated fact); abstention precision/recall.

### Evaluation design choices

- **Dev/test split.** The abstention threshold is tuned on dev only; headline numbers are on the untouched test split.
- **Faithfulness is lexical**, so it is validated: `eval/meta_eval.py` scores it on 40 hand-labelled claims and on deliberately corrupted real answers.
- **Oracle row.** `results.md` includes a run where the generator gets the gold chunks, which separates retrieval loss from generator loss.
- **Confidence intervals.** n is small; Wilson intervals are shown for the default configuration.

## Headline results (test split, n=37; default `section-120 / hybrid / k=3`)

| Hit@1 | Hit@3 | Evidence@3 | Faithfulness | Overall correct | False abstentions |
|---|---|---|---|---|---|
| 0.81 | 0.97 | 0.88 | 1.00 | 0.59 (95% CI 0.43-0.74) | 0.19 |

Retrieval is good (test Hit@3 is 0.94-1.00 in all 20 grid cells); end-to-end correctness is not, and faithfulness cannot see why. See `WRITEUP.md`.

## Optional: LLM generator

```bash
export GEMINI_API_KEY=...            # or OPENAI_API_KEY / ANTHROPIC_API_KEY; optional LLM_PROVIDER, LLM_MODEL
python -m rag.cli "What is the daily meal allowance?" --generator llm
python -m eval.run_eval --generator llm      # 3 configurations -> results/results_llm.md
```

Responses are cached in `.cache/llm/`. **The LLM code path was only tested against a fake HTTP transport** (see `tests/test_core.py`), not against live APIs. Model names are defaults you may need to update.
The lexical faithfulness metric will under-credit fluent paraphrases (see `results/meta_eval.md`), so interpret LLM faithfulness numbers with that in mind.

## Limitations (read these)

- The corpus and questions were written by one author (an AI assistant) and share vocabulary, so retrieval is easier than for real users. Absolute numbers are optimistic; comparisons between rows are more meaningful.
- 37 test questions: differences under about 0.15 are noise. Dev has only 2 unanswerable questions.
- No neural embedding retriever: model downloads were not possible in the build sandbox. `lsa` is the semantic baseline, and it cannot learn that "time off" means "annual leave" from 27 short documents.
- The fixes in the ablation table (superseded filter, per-document cap) were designed after looking at failures on these same questions, so their gains are upper bounds.
- The faithfulness metric misses single-word substitutions and flags some faithful paraphrases (quantified in `results/meta_eval.md`).

## Layout

```
rag/          text utils, corpus+chunkers, retrievers, generators, metrics, pipeline, cli, web app
eval/         validate_dataset, tune_abstain, run_eval, meta_eval, analyze_failures, harness
data/         docs/ (27), questions.jsonl (53), faithfulness_calibration.jsonl (40)
results/      generated tables, per-question records, failure analysis
tests/        25 unit and integration tests
run_all.py    reproduce everything
```
