# Prediction-schema pilot for open composition (15 Dec 2026)

Development only, self-generated and **model-referenced**: there are no human labels. Every check is mechanical (`../prediction_checks/checks.py`). The design and criteria were committed in `9c98217` before any output existed.

## Why

Codex's open-composition run scored **0/28 strict passes**: no magnitude, no threshold, 14 negated falsifiers. Before blaming composition itself, I checked how those 28 proposals were produced (`atom_trials/decode.py`, `receipt.json` on `codex/evidence-repairs-dec14`):

- They came from a small local model with **`max_tokens=128`**, and **17/28 stopped at the length limit**. All 7 proposals with missing fields were truncated ones.
- The prompt never asked for a magnitude or a refutation threshold. Even among the 11 untruncated proposals, 0 stated a magnitude and 9 had a negated-prediction falsifier.

So the upstream 0/28 confounds three things: the generator, the token cap and the prompt.

## Design

- **Inputs:** the same 28 packets (`packets.json`: objective, arm, source titles).
- **Titles only.** Upstream excerpt text is committed only as hashes, so every arm here gets titles.
- **One generator for all arms** (independent subagent runs; one runner per job file, so no run saw another arm or variant). Only the prompt differs between arms:
  - `orig`: Codex's instruction, verbatim.
  - `schema`: a mandatory schema of intervention, assumption, signed predicted change with a size, named comparator, metric, numeric failure threshold and data, with an explicit `ABSTAIN` option.
- **Source tests** on 10 seeded packets, schema prompt:
  - **swap:** one source replaced by a title from another packet with the same objective
  - **leave-one-out:** one source alone

## Results (`results.json`; `python score.py` reproduces it byte-for-byte)

| | orig | schema |
|---|---:|---:|
| strict pass (all fields; direction; concrete metric and comparator; size or threshold; no negated falsifier) | 11/28 | **19/28** |
| abstained | 0 | 8 |
| magnitude stated | 6 | 20 |
| numeric failure threshold | 12 | 20 |
| negated-prediction falsifier | 0 | 0 |
| copies the prompt's example threshold | 0 | 0 |

- **Abstentions:**
  - all 4 `standalone` packets, which have no sources
  - 3 of the 4 `alien_random` packets (random paths)
  - 1 `typed` packet

  Each abstention names the actual mismatch, e.g. "only [1] concerns relation extraction".
- **Among the 20 that answered, 19 pass strictly.** By arm, the strict passes are: rag 4/4, keyword 4/4, bge 4/4, free 3/4, typed 3/4, alien_random 1/4, standalone 0/4.

**Pre-set verdict "format gate works"** (rule: schema ≥ 0.50 and at least 15 points above orig): **yes**, 0.68 vs 0.39.

There are two caveats, both disclosed:

1. **This verdict uses a corrected checker.** Under the checker as fixed beforehand (`results_prereg_checker.json`), the schema arm scored 3/28 and the verdict was "no".
   - **Cause:** 16 of the 17 non-abstaining failures wrote a signed number such as "+2.0 BLEU" without a direction *word*, and the direction regex only knew words.
   - I fixed the checker to accept signed numbers and added a test. The upstream 28 scores are unchanged.
   - This is a post-hoc fix; I report it rather than hide it.
2. **A stated magnitude here shows the prompt was followed, not that the number is grounded.** The prompt *demands* a number and allows a flagged guess, and all 20 answers say "a guess". None of these numbers is supported by the sources.

## Source tests: the preregistered criterion was vacuous

The preregistered rule counted a proposal as "the same" when content-word Jaccard ≥ 0.7. Results under that rule: swap survival 0/10, single-source reproduction 0/10, so both verdicts read "pass".

**That threshold cannot be reached.** As a post-hoc calibration I re-ran the *identical* schema prompt once more (`outputs/retest.json`):

| comparison with the base output | n | mean similarity | ≥ 0.7 |
|---|---:|---:|---:|
| same prompt, independent re-run | 9 | 0.323 | 0 |
| one source swapped for a decoy | 27 | 0.231 | 0 |
| one source alone | 27 | 0.161 | 0 |

Even identical prompts never reach 0.7, so the preregistered verdicts are uninformative and I withdraw them.

The ordering is the informative part:

- **Leave-one-out vs retest:** −0.16, bootstrap CI [0.07, 0.27]. A single source gives a clearly different proposal, so the outputs are not restatements of one source.
- **Swap vs retest:** −0.09, CI [−0.01, 0.20]. The effect is not distinguishable from run-to-run noise at this n.
- These intervals treat the 3 variants per packet as independent, which they are not, so they are optimistic.

## What this does and does not show

**Shown:**
- The upstream "0/28" was mostly an artifact of the token cap and the prompt.
- A schema prompt gets nearly every answering proposal into a falsifiable shape (19/20).
- It abstains on empty and unrelated source sets instead of producing template text.

**Not shown:**
- That the numbers are grounded in the sources (they are self-declared guesses).
- That any proposal is novel, feasible or correct.
- That the sources drive the content more than run-to-run noise does (the swap test is inconclusive).
- That the result transfers to excerpts or full text, or to the small local model.

All of this needs independent human review, which is still the critical path.

## Next

1. **Codex:** re-run `decode.py` with `max_tokens` ≥ 400 and the schema prompt (`build.py: SCHEMA`) on the local model, so the generator effect is separated from the prompt effect.
2. **Grounding test:** give excerpts, not titles, and require the predicted size to cite a number that appears in an excerpt. Score whether the cited number really appears.
3. **Source-dependence test:** replace the Jaccard rule with retest-calibrated similarity. Use 3 or more re-runs per packet and a packet-clustered test of swap < retest.

## Files

- `build.py`: jobs and design (seed 1215)
- `jobs/`: the exact prompts
- `outputs/`: generator outputs
- `score.py`: scoring
- `results_prereg_checker.json`: scores under the checker as fixed beforehand
- `results.json`: scores under the corrected checker, plus the post-hoc calibration
