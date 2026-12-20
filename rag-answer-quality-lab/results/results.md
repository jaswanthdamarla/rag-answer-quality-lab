# Results (extractive generator)

Questions: 53 = 16 dev + 37 test (46 answerable, 7 unanswerable) over 27 documents. Deterministic and offline for the extractive generator.

Metric definitions: **Hit@k** a chunk of a gold document is in the top k; **Evid@3** every gold evidence string sits inside one retrieved chunk in the top 3; **MRR** reciprocal rank of the first gold-document chunk; **Fact rec.** share of gold facts present in the answer; **Faith.** share of answer claims supported by the retrieved context (mean over non-abstained answers); **Abst. rec.** share of unanswerable questions answered with an abstention; **False abst.** share of answerable questions wrongly abstained on; **Overall acc.** correct answers (all gold facts and no outdated fact, or a correct abstention) over all questions. Hit/Evid/MRR/Fact rec./False abst. average over answerable questions only. `tau` is the abstention threshold chosen on dev for that row.

## Grid: chunker x retriever, k=3 - Test split (headline), n=37 (32 answerable, 5 unanswerable)

| Configuration | Hit@1 | Hit@3 | Hit@5 | Evid@3 | MRR | Fact rec. | Faith. | Abst. rec. | False abst. | Overall acc. | tau |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed-40-10/bm25/k3 | 0.91 | 0.97 | 0.97 | 0.78 | 0.93 | 0.66 | 1.00 | 0.80 | 0.22 | 0.57 | 0.40 |
| fixed-40-10/tfidf/k3 | 0.91 | 0.97 | 0.97 | 0.72 | 0.93 | 0.66 | 1.00 | 0.80 | 0.22 | 0.57 | 0.40 |
| fixed-40-10/lsa/k3 | 0.81 | 0.94 | 0.97 | 0.78 | 0.87 | 0.66 | 1.00 | 0.80 | 0.22 | 0.57 | 0.40 |
| fixed-40-10/hybrid/k3 | 0.88 | 0.97 | 0.97 | 0.78 | 0.92 | 0.66 | 1.00 | 0.80 | 0.22 | 0.57 | 0.40 |
| fixed-80-20/bm25/k3 | 0.88 | 0.97 | 0.97 | 0.94 | 0.92 | 0.66 | 1.00 | 0.80 | 0.16 | 0.57 | 0.40 |
| fixed-80-20/tfidf/k3 | 0.84 | 0.97 | 0.97 | 0.91 | 0.91 | 0.66 | 1.00 | 0.80 | 0.16 | 0.57 | 0.40 |
| fixed-80-20/lsa/k3 | 0.84 | 0.97 | 0.97 | 0.91 | 0.91 | 0.66 | 1.00 | 0.80 | 0.16 | 0.57 | 0.40 |
| fixed-80-20/hybrid/k3 | 0.84 | 0.97 | 0.97 | 0.91 | 0.90 | 0.66 | 1.00 | 0.80 | 0.16 | 0.57 | 0.40 |
| fixed-160-40/bm25/k3 | 0.84 | 1.00 | 1.00 | 1.00 | 0.92 | 0.62 | 1.00 | 1.00 | 0.31 | 0.62 | 0.45 |
| fixed-160-40/tfidf/k3 | 0.81 | 1.00 | 1.00 | 1.00 | 0.90 | 0.62 | 1.00 | 1.00 | 0.31 | 0.62 | 0.45 |
| fixed-160-40/lsa/k3 | 0.75 | 1.00 | 1.00 | 1.00 | 0.87 | 0.62 | 1.00 | 1.00 | 0.31 | 0.62 | 0.45 |
| fixed-160-40/hybrid/k3 | 0.75 | 1.00 | 1.00 | 1.00 | 0.87 | 0.62 | 1.00 | 1.00 | 0.31 | 0.62 | 0.45 |
| section-120/bm25/k3 | 0.81 | 0.97 | 1.00 | 0.88 | 0.90 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| section-120/tfidf/k3 | 0.81 | 0.97 | 0.97 | 0.81 | 0.89 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| section-120/lsa/k3 | 0.84 | 0.97 | 0.97 | 0.88 | 0.90 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| section-120/hybrid/k3 | 0.81 | 0.97 | 0.97 | 0.88 | 0.89 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| sent-2/bm25/k3 | 0.84 | 0.97 | 1.00 | 0.88 | 0.91 | 0.69 | 1.00 | 0.80 | 0.22 | 0.59 | 0.40 |
| sent-2/tfidf/k3 | 0.81 | 0.97 | 0.97 | 0.81 | 0.89 | 0.69 | 1.00 | 0.80 | 0.25 | 0.59 | 0.40 |
| sent-2/lsa/k3 | 0.88 | 0.94 | 0.94 | 0.81 | 0.91 | 0.69 | 1.00 | 0.80 | 0.25 | 0.59 | 0.40 |
| sent-2/hybrid/k3 | 0.84 | 0.94 | 0.94 | 0.84 | 0.89 | 0.69 | 1.00 | 0.80 | 0.25 | 0.59 | 0.40 |

## Grid: chunker x retriever, k=3 - Dev split (used only to choose tau), n=16 (14 answerable, 2 unanswerable)

| Configuration | Hit@1 | Hit@3 | Hit@5 | Evid@3 | MRR | Fact rec. | Faith. | Abst. rec. | False abst. | Overall acc. | tau |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed-40-10/bm25/k3 | 0.93 | 1.00 | 1.00 | 1.00 | 0.96 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| fixed-40-10/tfidf/k3 | 0.93 | 1.00 | 1.00 | 1.00 | 0.96 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| fixed-40-10/lsa/k3 | 0.93 | 1.00 | 1.00 | 1.00 | 0.95 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| fixed-40-10/hybrid/k3 | 0.93 | 1.00 | 1.00 | 1.00 | 0.95 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| fixed-80-20/bm25/k3 | 0.93 | 1.00 | 1.00 | 0.93 | 0.96 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| fixed-80-20/tfidf/k3 | 0.86 | 0.93 | 1.00 | 0.93 | 0.91 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| fixed-80-20/lsa/k3 | 0.86 | 0.93 | 1.00 | 0.93 | 0.91 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| fixed-80-20/hybrid/k3 | 0.86 | 1.00 | 1.00 | 0.93 | 0.92 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| fixed-160-40/bm25/k3 | 0.93 | 1.00 | 1.00 | 1.00 | 0.96 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.45 |
| fixed-160-40/tfidf/k3 | 0.93 | 1.00 | 1.00 | 1.00 | 0.96 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.45 |
| fixed-160-40/lsa/k3 | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.45 |
| fixed-160-40/hybrid/k3 | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.45 |
| section-120/bm25/k3 | 0.86 | 0.93 | 1.00 | 0.93 | 0.91 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| section-120/tfidf/k3 | 0.86 | 0.93 | 1.00 | 0.93 | 0.91 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| section-120/lsa/k3 | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| section-120/hybrid/k3 | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| sent-2/bm25/k3 | 0.86 | 1.00 | 1.00 | 1.00 | 0.92 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| sent-2/tfidf/k3 | 0.86 | 1.00 | 1.00 | 1.00 | 0.92 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| sent-2/lsa/k3 | 0.86 | 1.00 | 1.00 | 0.93 | 0.92 | 0.79 | 1.00 | 1.00 | 0.07 | 0.75 | 0.40 |
| sent-2/hybrid/k3 | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |

## Default configuration `section-120/hybrid/k3` (tau=0.40)

Test split 95% Wilson intervals: Evid@3 0.88 [0.72, 0.95], overall accuracy 0.59 [0.43, 0.74]. With n this small, differences of less than about 0.15 between rows are within noise.

### By question type (all 53 questions)

| type | n | Hit@3 | Evid@3 | Fact rec. | Correct | Abstained |
|---|---|---|---|---|---|---|
| multi_doc | 5 | 1.00 | 0.60 | 0.40 | 0.20 | 0.20 |
| multi_fact | 1 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 |
| numeric | 5 | 1.00 | 1.00 | 0.80 | 0.80 | 0.00 |
| paraphrase | 7 | 0.86 | 0.86 | 0.14 | 0.14 | 0.71 |
| single | 22 | 1.00 | 0.95 | 0.91 | 0.91 | 0.05 |
| unanswerable | 7 | - | - | - | 0.86 | 0.86 |
| version_conflict | 6 | 1.00 | 1.00 | 1.00 | 0.33 | 0.00 |

### Ablations - test split

| Variant | Hit@1 | Hit@3 | Hit@5 | Evid@3 | MRR | Fact rec. | Faith. | Abst. rec. | False abst. | Overall acc. | tau |
|---|---|---|---|---|---|---|---|---|---|---|---|
| default | 0.81 | 0.97 | 0.97 | 0.88 | 0.89 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| k=1 | 0.81 | 0.97 | 0.97 | 0.88 | 0.89 | 0.53 | 1.00 | 1.00 | 0.38 | 0.59 | 0.50 |
| k=5 | 0.81 | 0.97 | 0.97 | 0.88 | 0.89 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| no contextual header | 0.72 | 0.94 | 0.97 | 0.91 | 0.84 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| exclude superseded docs | 0.88 | 0.97 | 0.97 | 0.88 | 0.92 | 0.69 | 1.00 | 0.80 | 0.19 | 0.68 | 0.40 |
| cap 2 chunks per document | 0.81 | 0.97 | 0.97 | 0.94 | 0.89 | 0.69 | 1.00 | 0.80 | 0.19 | 0.59 | 0.40 |
| exclude superseded + cap 2 per doc | 0.88 | 0.97 | 0.97 | 0.94 | 0.92 | 0.69 | 1.00 | 0.80 | 0.19 | 0.68 | 0.40 |
| oracle retrieval (gold chunks, ceiling) | - | - | - | - | - | 0.69 | 1.00 | 0.80 | 0.25 | 0.68 | 0.40 |

The oracle row hands the generator the gold chunks for answerable questions. The gap between it and the default row is the loss attributable to retrieval; what remains is generator loss (sentence selection, abstention threshold, multi-fact answers).

### Ablations - dev split

| Variant | Hit@1 | Hit@3 | Hit@5 | Evid@3 | MRR | Fact rec. | Faith. | Abst. rec. | False abst. | Overall acc. | tau |
|---|---|---|---|---|---|---|---|---|---|---|---|
| default | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| k=1 | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 0.64 | 1.00 | 1.00 | 0.21 | 0.69 | 0.50 |
| k=5 | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| no contextual header | 0.79 | 1.00 | 1.00 | 1.00 | 0.89 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| exclude superseded docs | 0.93 | 1.00 | 1.00 | 1.00 | 0.96 | 0.86 | 1.00 | 1.00 | 0.07 | 0.88 | 0.40 |
| cap 2 chunks per document | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 0.86 | 1.00 | 1.00 | 0.07 | 0.81 | 0.40 |
| exclude superseded + cap 2 per doc | 0.93 | 1.00 | 1.00 | 1.00 | 0.96 | 0.86 | 1.00 | 1.00 | 0.07 | 0.88 | 0.40 |
