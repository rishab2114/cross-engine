# Phase 2B composition recheck

19 December 2026 UTC • Development only • [Original replay and interpretation](AUDIT.md)

The original study and all of its outputs remain in place. This directory is an independent follow-up to commit 4f273021768f251c7c7b57c4e0349e4e4d20f780. Keep the main comparison sealed. The 20 questions here have already been used.

## What changed

* **Evidence exposure.** The whole-quote arm keeps the same five works and selects complete, verbatim spans under the smaller of the original atom evidence length and 2,500 characters. On base packets it exposed 173/202 complete spans versus 152/202 with 2,431 fewer characters overall. Both covered 99 works. This measures quote visibility. Token counts, source utility and supported hypotheses can differ. See [per-question allocations](packing.json).
* **Source dependence.** Each question has four evidence formats (T, R, A and whole) and three independent requests (base, identical repeat with another seed, replacement of the first paper). Seeds match across formats. Only pass the individual request into a fresh context. Formats can be recognizable. The private manifest includes arm identities and selected indices. No hypothesis is deleted on a diagnostic failure.
* **Grounding.** A structured proposal needs a donor and target with slots, a bridge, assumption, intervention, comparator, metric, direction, size field and falsifier. Keep unknown size null. Any supplied prediction magnitude stays unverified. Role support is checked separately by locating a verbatim string of at least four words in the declared slot and its original abstract. All matching slots are shown without silently reassigning credit. This cannot check entailment. Measurement checks cover explicit claims only, matching decimal values with sign and a small literal unit vocabulary in the cited quote. Claims omitted from the list, cropped qualifiers, denominators, implicit direction and estimand differences require human review. Empty claims provide no evidence of accuracy.
* **Noise control.** For complete structured triples only, average token-set Jaccard distance over intervention, metric, comparator and direction separately, then subtract base-to-repeat distance from base-to-swap distance. Positive excess indicates more wording change after replacement. It cannot establish scientific dependence. Inspect whether slot one was cited correctly. Missing triples give null, never zero. A single repeat provides a noisy reference.
* **Statistics.** The optional sidecar displays registered and count-based p values together, using Holm-adjusted values for the other secondary family. Its own rate validator rejects off-grid counts with zero relative tolerance. In the synthetic tie example p changes from .006298 to .067889. The original registered test and its existing amendment remain untouched. Flag discordant decisions and avoid robust superiority claims. No main results were opened.

## Local smoke test

One economics question (econ04), two packet types and three conditions each. Both versions used the same local GGUF identified by SHA-256 in the receipts, llama-cpp-python 0.3.38, ChatML, CPU, two threads, temperature 0.3 and fresh contexts. The first version used a numeric example and a 384-token cap. Three replies were cut short. All three parseable replies repeated the example magnitude, including with different spacing. None matched a quoted measurement. The scorer accepts a single complete JSON code fence and never repairs truncated JSON.

Version two removed the example value, added JSON grammar and raised the cap to 640 tokens. Two outputs still truncated, three were incomplete, and one was structured. Neither run produced a proposal with two verified role quotes or a complete structured triple. The calibrated effect is undefined. These simultaneous changes and one question cannot establish an advantage. See [first receipt](smoke_v1.json) and [revised receipt](smoke_v2.json).

Only 6 of 240 requests were generated per version. Do not scale this generator on that evidence. The next small experiment should provide stable span identifiers with deterministic quote lookup and independently rate whether selected spans actually support each proposed role. Keep free-text speculative bridges available. No quality gate was introduced.

## Replay

From this directory with Python 3.12, NumPy 2.3.5, SciPy 1.17.0 and pytest 9.2.0, use fresh output paths.

```sh
python -m pytest -q test_recheck.py
python audit_previous.py ../../.. | diff - prior.json
python pack.py ../../.. | diff - packing.json
python robustness.py
python packets.py /tmp/phase2-requests
# Optional local six-request pilot using compatible ChatML GGUF weights
python pilot.py /path/to/model.gguf /tmp/pilot-v2 v2
python assess.py /tmp/pilot-v2 /tmp/summary-v2.json v2
python review_sheet.py /tmp/pilot-v2 /tmp/review-v2 v2
```

Use v1 and fresh paths for the earlier pilot. The scorer expects a directory of response JSON files with id, answer, stop and model_sha256. Raw answers stay local. Keep private.json away from reviewers. Share only review.json with authorized evaluators. Have independent reviewers record yes, no or uncertain for each dimension, cite passages, and identify an actual prior test or document the search scope. Record disagreements before adjudication. The export includes the same source abstracts in slot order without arm labels. Ratings are blank. Avoid using these spent questions to select and confirm a winning method.

Ten focused tests passed. They include the actual label_ideas function body with mocked study I/O and synthetic boolean and invalid values. This isolates the function from application imports. The full upstream test suite was not run here.
