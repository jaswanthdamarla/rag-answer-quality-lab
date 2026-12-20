# Evaluating the faithfulness metric

The faithfulness metric is lexical (term coverage + number match + negation agreement), not an LLM or NLI judge. This file measures what it can and cannot catch. Calibration labels were written by hand before the metric was run on them; the metric's threshold (0.8) was fixed in advance. I first implemented sentence-pair windows, saw below that they score worse (they let a claim borrow a number from the neighbouring sentence), and switched the default to single-sentence windows, so the default row is slightly optimistic because the choice was made on this same set.

## 1. Hand-labelled calibration set (40 claims: 17 supported, 23 unsupported)

Positive = unfaithful. Recall = share of unsupported claims flagged; false-flag rate = share of supported claims wrongly flagged.

| windows | threshold | recall (unsupported caught) | precision | false-flag rate (supported flagged) | accuracy |
|---|---|---|---|---|---|
| single sentence | 0.6 | 0.65 | 0.94 | 0.06 | 0.78 |
| single sentence | 0.7 | 0.74 | 0.89 | 0.12 | 0.80 |
| single sentence | 0.8 | 0.83 | 0.79 | 0.29 | 0.78 |
| single sentence | 0.9 | 0.96 | 0.65 | 0.71 | 0.68 |
| single sentence | 1.0 | 0.96 | 0.65 | 0.71 | 0.68 |
| sentence pairs | 0.6 | 0.52 | 0.92 | 0.06 | 0.70 |
| sentence pairs | 0.7 | 0.57 | 0.87 | 0.12 | 0.70 |
| sentence pairs | 0.8 | 0.65 | 0.75 | 0.29 | 0.68 |
| sentence pairs | 0.9 | 0.78 | 0.62 | 0.65 | 0.60 |
| sentence pairs | 1.0 | 0.78 | 0.62 | 0.65 | 0.60 |

### Per category at threshold 0.8, single-sentence windows (the pipeline default)

| category | n | label | metric correct |
|---|---|---|---|
| supported_compression | 1 | supported | 1/1 |
| supported_paraphrase | 12 | supported | 7/12 |
| supported_verbatim | 4 | supported | 4/4 |
| unsupported_antonym | 1 | unsupported | 0/1 |
| unsupported_entity | 1 | unsupported | 1/1 |
| unsupported_extra | 4 | unsupported | 4/4 |
| unsupported_negation | 4 | unsupported | 4/4 |
| unsupported_number | 6 | unsupported | 6/6 |
| unsupported_swap | 6 | unsupported | 3/6 |
| unsupported_unrelated | 1 | unsupported | 1/1 |

Misses at the default setting:

- c02 wrongly flagged (supported claim): "Employees working full time get 24 paid vacation days each year."
- c10 wrongly flagged (supported claim): "A password needs to be 14 characters or more."
- c13 missed (unsupported claim): "Multi-factor authentication is optional for company systems."
- c19 missed (unsupported claim): "Pro costs $23 per host per month if billed monthly."
- c22 wrongly flagged (supported claim): "Uptime below 95.0% earns a 50% credit."
- c32 missed (unsupported claim): "The secondary on-call engineer gets $350 per week."
- c33 wrongly flagged (supported claim): "Production data is deleted within 30 days after an account is closed."
- c36 missed (unsupported claim): "The secondary caregiver receives 18 weeks of paid parental leave."
- c38 wrongly flagged (supported claim): "Unused sick days don't roll over."

## 2. Corruption test on real pipeline answers

Corrupted copies of the pipeline's 39 real non-abstained answers (default configuration, all questions), threshold 0.8.
False-flag rate on the 39 untouched answers: 0/39.

| corruption | answers it applies to | detected | detection rate |
|---|---|---|---|
| number changed | 37 | 36 | 0.97 |
| one entity word swapped | 14 | 1 | 0.07 |
| sentence from another document appended | 39 | 39 | 1.00 |
| fabricated claim appended | 39 | 39 | 1.00 |
| negation flipped | 25 | 24 | 0.96 |

Reading: on real answers the metric catches changed numbers, flipped negations and appended or fabricated claims almost every time, and it did not flag any untouched answer. It is nearly blind to a single swapped word (a plan name, an antonym) because the replacement leaves almost all terms shared with the context, and it only catches about half of 'right number attached to the wrong subject' errors in the calibration set. In the other direction it flags faithful paraphrases that use different vocabulary. Treat it as a screen for gross hallucination and as a way to rank systems, not as proof that an answer is correct. A strong faithfulness number does not imply a correct answer: see failures.md for faithful-but-wrong answers.
