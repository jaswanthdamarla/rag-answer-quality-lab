# RAG Answer Quality Lab

An offline, deterministic Retrieval-Augmented Generation (RAG) Q&A system and evaluation harness over **27 company handbook documents** and **53 labelled questions**. It measures **retrieval hit-rate**, **answer faithfulness**, and **end-to-end correctness**, validates the faithfulness metric itself, and breaks down every failure by root cause.

Runs completely **offline with no API key required** (Python, `numpy`, `scikit-learn`). An optional LLM generator (`Gemini`, `OpenAI`, or `Anthropic`) is included.

---

## Project Overview

| Deliverable | Location |
|---|---|
| RAG pipeline, CLI, and web UI | `rag/` |
| Evaluation harness & experiment grid | `eval/run_eval.py` → [`results/results.md`](results/results.md), [`results/results.csv`](results/results.csv), `results/results.json` |
| Failure analysis & root-cause write-up | [`WRITEUP.md`](WRITEUP.md) · detail in [`results/failures.md`](results/failures.md) |
| Faithfulness metric validation | [`results/meta_eval.md`](results/meta_eval.md) |
| Abstention threshold tuning sweep | [`results/tune_abstain.md`](results/tune_abstain.md) |
| Automated test suite (25 tests) | `tests/test_core.py` |
| AI usage disclosure | [`AI_USAGE.md`](AI_USAGE.md) |

---

## Quick Start

**Requirements:** Python 3.10+

```bash
# 1. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Reproduce everything (~30-60s, offline, no API key)
python run_all.py

# 4. Launch the interactive web UI (http://127.0.0.1:8000)
python -m rag.app

# 5. Ask a question from the CLI
python -m rag.cli "How many days of annual leave do full-time employees get?"
```

> **Note:** If `HTTP_PROXY` is set in your shell without `NO_PROXY`, run tests or `run_all.py` with `NO_PROXY=127.0.0.1,localhost` so `test_web_api_roundtrip` connects directly to `127.0.0.1`.

### Running Individual Steps

| Step | Command |
|---|---|
| Validate dataset labels against docs | `python -m eval.validate_dataset` |
| Run unit & integration tests (25) | `pytest -q` |
| Tune abstention threshold (`tau`) on dev | `python -m eval.tune_abstain` |
| Run 20-config experiment grid + ablations | `python -m eval.run_eval` |
| Evaluate the faithfulness metric | `python -m eval.meta_eval` |
| Generate per-question failure analysis | `python -m eval.analyze_failures` |

---

## Corpus & Evaluation Dataset

`data/docs/` contains **27 short handbook documents** for a fictional observability company (**Tidewell**) covering HR, finance, security, SRE, API, and billing policies. Using a fictional corpus ensures answers must come from retrieval rather than model memory.

The corpus deliberately includes real-world RAG failure traps:

| Trap Type | Example |
|---|---|
| **Superseded documents** | `travel-policy-2023` (marked `SUPERSEDED`) contradicts `travel-policy-2025` (e.g., `$60/day` vs. `$55/day` meals, `$220/night` vs. `$180/night` lodging) |
| **Near-duplicate numbers** | `"within 30 days"` appears in five documents; pricing tiers share phrasing |
| **Multi-document joins** | Questions requiring facts split across two documents (e.g., approval limits + required quote count) |
| **Unanswerable questions** | Questions outside the corpus (e.g., CEO name, SAML SSO) where the correct behavior is to abstain |

`data/questions.jsonl` holds **53 labelled questions** split into **dev (16: 14 answerable, 2 unanswerable)** and **test (37: 32 answerable, 5 unanswerable)**. Every question specifies gold documents, verbatim evidence strings, accepted answer facts, and forbidden (outdated) facts. `eval/validate_dataset.py` fails loudly if any label does not match the corpus.

| Question Type | Count (`n=53`) |
|---|---|
| `single` | 22 |
| `paraphrase` | 7 |
| `unanswerable` | 7 |
| `version_conflict` | 6 |
| `multi_doc` | 5 |
| `numeric` | 5 |
| `multi_fact` | 1 |

---

## How the Pipeline Works

```mermaid
flowchart LR
    Docs["27 Docs (data/docs/)"] --> Chunk["Chunking (rag/corpus.py)"]
    Chunk --> Index["Retrieval Index (rag/retrieval.py)"]
    Q["User Question"] --> Index
    Index --> TopK["Top-k Chunks (+ optional superseded filter / per-doc cap)"]
    TopK --> Gen["Generator (rag/generate.py)"]
    Gen --> Ans["Answer + Citations / Abstention"]
    Ans --> Eval["Metrics (rag/metrics.py)"]
    TopK --> Eval
```

| Stage | Module | Implementation |
|---|---|---|
| **Chunking** | `rag/corpus.py` | `fixed-40-10`, `fixed-80-20`, `fixed-160-40` (word windows), `section-120` (heading-aware), `sent-2` (sentence windows) |
| **Retrieval** | `rag/retrieval.py` | `bm25` (Okapi BM25), `tfidf` (unigram + bigram cosine), `lsa` (TF-IDF + TruncatedSVD), `hybrid` (Reciprocal Rank Fusion of `bm25` + `lsa`). Optional contextual headers, superseded-doc filter, and per-document cap |
| **Generation** | `rag/generate.py` | Default **extractive** generator quotes best-matching sentences (max 2) and abstains below coverage threshold `tau` (tuned on dev only). Optional `LLMGenerator` supports Gemini, OpenAI, and Anthropic |
| **Evaluation** | `rag/metrics.py` | `hit@k`, `recall@k`, `evidence@k` (gold string intact inside one chunk), `MRR`, lexical `faithfulness`, `fact_recall`, strict `correct` (all facts present, zero forbidden facts, or correct abstention) |

### Evaluation Design Choices

- **Strict dev/test split:** The abstention threshold (`tau = 0.40`) is tuned on dev only; headline metrics are reported on the untouched test split (`n=37`).
- **Oracle ceiling row:** Passes gold chunks directly to the generator to separate retrieval loss from generator loss.
- **Metric validation:** Because faithfulness is a lexical proxy, `eval/meta_eval.py` tests it against **40 hand-labelled claims** and deliberately corrupted real answers.
- **Uncertainty intervals:** Test headline metrics include 95% Wilson confidence intervals (`n` is small, so differences under `~0.15` are within noise).

---

## Headline Results

### Default Configuration (`section-120 / hybrid / k=3`, `tau=0.40`, test split `n=37`)

| Hit@1 | Hit@3 | Hit@5 | Evid@3 | MRR | Fact Rec. | Faith. | Abst. Rec. | False Abst. | Overall Acc. |
|---|---|---|---|---|---|---|---|---|---|
| 0.81 | 0.97 | 0.97 | 0.88 *(CI 0.72–0.95)* | 0.89 | 0.69 | 1.00 | 0.80 | 0.19 | **0.59** *(CI 0.43–0.74)* |

Across all **20 grid configurations** (`5 chunkers × 4 retrievers`), test **Hit@3 ranges from 0.94 to 1.00**, while end-to-end **overall accuracy stays flat at 0.57–0.62**.

### Performance by Question Type (all 53 questions, default config)

| Type | n | Hit@3 | Evid@3 | Fact Rec. | Correct | Abstained |
|---|---|---|---|---|---|---|
| `single` | 22 | 1.00 | 0.95 | 0.91 | 0.91 | 0.05 |
| `numeric` | 5 | 1.00 | 1.00 | 0.80 | 0.80 | 0.00 |
| `multi_fact` | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 |
| `unanswerable` | 7 | - | - | - | 0.86 | 0.86 |
| `version_conflict` | 6 | 1.00 | 1.00 | 1.00 | 0.33 | 0.00 |
| `multi_doc` | 5 | 1.00 | 0.60 | 0.40 | 0.20 | 0.20 |
| `paraphrase` | 7 | 0.86 | 0.86 | 0.14 | 0.14 | 0.71 |

### Ablations & Oracle Ceiling (test split, `n=37`)

| Variant | Hit@1 | Hit@3 | Evid@3 | MRR | Fact Rec. | Faith. | Abst. Rec. | False Abst. | Overall Acc. | tau |
|---|---|---|---|---|---|---|---|---|---|---|
| `default` (`section-120/hybrid/k3`) | 0.81 | 0.97 | 0.88 | 0.89 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| `k=1` | 0.81 | 0.97 | 0.88 | 0.89 | 0.53 | 1.00 | 1.00 | 0.38 | 0.59 | 0.50 |
| `k=5` | 0.81 | 0.97 | 0.88 | 0.89 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| `no contextual header` | 0.72 | 0.94 | 0.91 | 0.84 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| `exclude superseded docs` | 0.88 | 0.97 | 0.88 | 0.92 | 0.69 | 1.00 | 0.80 | 0.19 | **0.68** | 0.40 |
| `cap 2 chunks per document` | 0.81 | 0.97 | 0.94 | 0.89 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| `exclude superseded + cap 2 per doc` | 0.88 | 0.97 | 0.94 | 0.92 | 0.69 | 1.00 | 0.80 | 0.19 | **0.68** | 0.40 |
| `oracle retrieval (gold chunks ceiling)` | - | - | - | - | 0.69 | 1.00 | 0.80 | 0.25 | **0.68** | 0.40 |

---

## Key Findings: What Failed and Why

1. **Retrieval is not the bottleneck.** Test `Hit@3` is `0.94–1.00` across every chunker/retriever pair. Excluding superseded documents raises test accuracy from **0.59 → 0.68** (`22/37 → 25/37`), matching the oracle ceiling—so perfect retrieval alone adds nothing more for this generator.
2. **Faithfulness `1.00` hides wrong answers.** All **10 wrong non-abstained answers** were fully faithful to the retrieved text—for example, quoting both `travel-policy-2023` (`$60/day`) and `travel-policy-2025` (`$55/day`) side by side.
3. **Breakdown of the 18 wrong answers (of 53):**

| Root Cause | Count | What Happened |
|---|---|---|
| Wrong abstention | 7 | Generator abstains when query phrasing differs from doc wording (`5/7` paraphrase questions abstain). Lowering `tau` hurts unanswerable recall (`1.00` at `0.45` → `0.20` at `0.25`) |
| Outdated version | 4 | Retrieved both `2023` and `2025` policy chunks and quoted contradictory numbers. Fixed by filtering `SUPERSEDED` docs |
| Retrieval misses | 3 | Stemming miss (`"respond"` vs. `"response"`) and two multi-doc queries dominated by one document |
| Wrong sentence chosen | 2 | Picked on-call comp time off over annual leave; failed range reasoning on `98%` uptime |
| Incomplete multi-hop | 1 | Both docs retrieved, but `max_sentences=2` truncated the answer |
| Answered unanswerable | 1 | Quoted Pro API rate limit when asked about max dashboards on Pro |

---

## Metric Validation: Can We Trust Faithfulness?

The lexical faithfulness metric checks three conditions per claim against a single retrieved sentence (`threshold = 0.8`): content-term coverage, exact number match, and negation agreement.

### 1. Hand-Labelled Calibration Set (`40` claims: `17` supported, `23` unsupported)

| Windows | Threshold | Recall (unsupported caught) | Precision | False-Flag Rate | Accuracy |
|---|---|---|---|---|---|
| Single sentence *(default)* | **0.8** | **0.83** | **0.79** | **0.29** *(5/17)* | **0.78** |
| Single sentence | 0.7 | 0.74 | 0.89 | 0.12 | 0.80 |
| Sentence pairs | 0.8 | 0.65 | 0.75 | 0.29 | 0.68 |

### 2. Corruption Test on Real Answers (`39` non-abstained answers, `0/39` false flags untouched)

| Corruption Type | Applicable | Detected | Detection Rate |
|---|---|---|---|
| Sentence from another document appended | 39 | 39 | **1.00** |
| Fabricated claim appended | 39 | 39 | **1.00** |
| Number changed | 37 | 36 | **0.97** |
| Negation flipped | 25 | 24 | **0.96** |
| One entity word swapped | 14 | 1 | **0.07** |

**Takeaway:** The lexical metric reliably catches gross hallucinations (altered numbers, flipped negations, fabricated or foreign claims), but misses subtle single-word swaps (antonyms, wrong plan names) and flags faithful paraphrases using different vocabulary.

---

## Optional: LLM Generator

No API key is needed for the default workflow. To test the optional abstractive generator:

```bash
export GEMINI_API_KEY=...              # or OPENAI_API_KEY / ANTHROPIC_API_KEY
                                       # optional: LLM_PROVIDER, LLM_MODEL
python -m rag.cli "What is the daily meal allowance?" --generator llm
python -m eval.run_eval --generator llm   # runs 3 configs -> results/results_llm.md
```

Responses are cached in `.cache/llm/`. The LLM code path was tested only against a fake HTTP transport (`tests/test_core.py`), not against a live API.

---

## Limitations

- **Shared author vocabulary:** The corpus and questions were written together (see [`AI_USAGE.md`](AI_USAGE.md)), making retrieval easier than with real user queries. Relative comparisons matter more than absolute scores.
- **Small sample size:** Only `37` test questions (`2` unanswerable in dev for tuning `tau`), so gaps under `~0.15` are noise.
- **No neural retriever or reranker:** `lsa` is the offline semantic baseline and cannot learn synonyms like `"time off"` ≈ `"annual leave"` from 27 short documents.
- **Post-hoc ablations:** The superseded filter and per-document cap were designed after inspecting failures on these same questions, so their gains are upper bounds.
- **Lexical faithfulness limits:** Nearly blind to single-word substitutions (`1/14`) and over-flags rephrased supported claims (`5/17`).

---

## Repository Layout

```text
rag-answer-quality-lab/
├── rag/          # text utils, chunkers, BM25/TF-IDF/LSA/hybrid retrievers, generators, metrics, pipeline, CLI, web app
├── eval/         # validate_dataset, tune_abstain, run_eval, meta_eval, analyze_failures, harness
├── data/         # docs/ (27 markdown files), questions.jsonl (53), faithfulness_calibration.jsonl (40)
├── results/      # generated tables (md/csv/json), per-question JSONL, meta-eval & failure analysis
├── tests/        # 25 unit and integration tests
├── run_all.py    # one-command reproducible pipeline
├── WRITEUP.md    # concise summary of what failed and why
└── AI_USAGE.md   # transparent AI usage disclosure
```
