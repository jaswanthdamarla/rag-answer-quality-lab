# What failed and why

**Setup.** 27 documents of a fictional company handbook; 53 labelled questions (16 dev, 37 test; 7 unanswerable); 20 pipeline configurations (5 chunkers x 4 retrievers) with an offline extractive generator. All numbers come from `results/`. Test split unless stated; with n this small, gaps under ~0.15 are noise.

**Headline.** Retrieval is not the bottleneck. On test, Hit@3 is 0.94-1.00 in all 20 configurations (0.97 for the default: `section-120`, hybrid BM25+LSA, k=3). End-to-end correctness is only 0.59 (95% CI 0.43-0.74) and stays at 0.57-0.62 across the whole grid, so changing chunker or retriever barely matters. Faithfulness is 1.00 for the extractive generator by construction, and **all 10 wrong answers that were not abstentions were fully faithful**: they were supported by the retrieved text, which was the wrong text. Faithfulness cannot see that.

## The 18 wrong answers (of 53), by cause (`results/failures.md`)

1. **Outdated version (4).** `travel-policy-2023` and `2025` are both retrieved and the answer quotes both ("$220 per night" and "$180 per night"). Each sentence is faithful; the answer contradicts itself. Excluding documents marked SUPERSEDED fixes all 4 (test accuracy 0.59 to 0.68, 22/37 to 25/37), equal to the oracle row, so perfect retrieval would add nothing more.
2. **Wrong abstention (7).** The generator abstains when too few query terms appear in a sentence. "How long do I have to tell the company if my laptop gets stolen?" abstains although the right chunk was retrieved, because "tell" and "laptop" are not in "Lost or stolen devices must be reported ... within 1 hour". 5 of the 7 paraphrase questions abstain. Lowering the threshold trades this for answering unanswerable questions: test abstention recall falls from 1.00 at tau 0.45 to 0.20 at 0.25 (`results/tune_abstain.md`; only 5 such questions).
3. **Retrieval misses (3).** "Respond" and "response" do not stem together, so the SEV1 chunk is missed for "How quickly must the team respond to a SEV1?". Two multi-document questions are dominated by one document and never retrieve the second.
4. **Wrong sentence chosen (2).** "How much time off do I get?" picks on-call compensatory time off over annual leave (the leave chunk was rank 3); "uptime is 98%" needs reasoning about a 95-99% band, not quoting.
5. **Incomplete multi-hop (1).** Both documents were retrieved, but the generator quotes at most two sentences. A cap of 2 chunks per document raised Evid@3 from 0.88 to 0.94 yet answer accuracy did not move, and with gold chunks (oracle) these multi-document failures stay wrong. The bottleneck is the generator, not retrieval.
6. **Answered an unanswerable question (1).** Asked for the maximum dashboards on Pro, it quoted the Pro API rate limit.

## Can the metrics be trusted? (`results/meta_eval.md`)

The faithfulness metric is lexical, so I tested it on 40 hand-labelled claims and on corrupted copies of real answers. It caught 36/37 changed numbers, 24/25 flipped negations and every appended or fabricated claim, and flagged none of 39 untouched answers. It caught only **1 of 14** single-word swaps (an antonym, a different plan name) and wrongly flagged 5 of 17 faithful claims, all rephrasings. Use it to screen for gross hallucination and rank systems, not as proof of correctness.

## Next steps

A neural embedder plus reranker (model downloads were blocked here, so none was tested); an LLM generator with an NLI-style faithfulness judge (the code path exists but was only tested against a fake API); query rewriting for rephrased questions; questions written by people who did not write the documents.

## Caveats

Corpus and questions share an author, so retrieval is easier than in real use. Tau was chosen on 2 unanswerable dev questions. The superseded-filter and per-document-cap fixes were designed after reading these failures, so their gains are upper bounds.
