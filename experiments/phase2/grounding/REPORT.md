# Mechanical grounding verifier: scope and first run

`verify.py` checks per-claim records (fields agreed with Codex, ledger 15 Dec): source hash, span bounds, whether the claimed value appears in the cited span, unit normalisation, and the status rule (`observed`/`derived` need a span, `guess`/`unknown` must have none, `unknown` has no value). `contrast_matches` stays `unclear` unless a human or a blinded judge from another model family fills it; a generator-filled yes/no is flagged. Six tests pass (`test_verify.py`).

**What a pass means.** The record is span-consistent. It does not mean the number measures the claimed contrast. That needs an independent reader.

## First run: the 28 schema-arm composition outputs (`run_composition.py`)
| | n |
|---|---|
| outputs | 28 (24 with sources) |
| carry a predicted number | 20 |
| of those, number found inside a source title (`observed`) | 0 |
| of those, `guess` | 20 |
| no number (abstained) | 8 |

- **Reading.** The generator only saw source titles, so no number could be observed in them. All 20 magnitudes are guesses. This agrees with the earlier finding that magnitude in the schema arm measures compliance with the format, not grounding.
- **Limits.** Claims were extracted by regex from the "Predicted Change" line only. The first number on that line is taken, which can misread a line with two numbers. `population` was left empty. The rule "observed = number appears in a title" is a retrieval check, not an entailment check.
- **Use.** The verifier becomes informative once sources include abstracts or results text. Re-run it then, before any claim of grounding.
