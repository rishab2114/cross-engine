# What should Cross Engine build next?

Development run, 13 December 2026. [Initial plan](PLAN.md) · [Self-run](self_receipt.json) · [Heat run](heat_receipt.json) · [Prior-art search](prior.json) · [Ranking comparison](portfolio.json) · [Memory replay](replay.json)

**Build a record of failed comparisons and missing measurements before adding more generators.** That is my interpretation after inspecting the results. The program produced candidate connections. The recommendations and specific experimental designs below are human-readable interpretations by the coding assistant. No independent scientist has validated them.

## What the engine returned

I used two objectives and five SciSpace searches. No hand-entered pair, equation, variable dictionary, intervention or expected answer. Every returned abstract snippet was eligible. Search terms and result ordering constrain exploration. The 60 self-development and 40 heat records yielded 57 and 38 records after basic deduplication. Source numbers below refer to [self](self_sources.json) and [heat](heat_sources.json) with zero-based sentence positions after the final colon. Receipts include source links, search text, snippet hashes and selected outputs. Some snippets end mid-sentence. Never interpret a quoted direction as an established effect.

| Objective | Sentence atoms | Free paths | Typed paths | First typed result, reviewed |
|---|---:|---:|---:|---|
| Generate diverse grounded hypotheses | 220 | 2,418 | 571 | 4-0:1 → 2-16:1 → 2-9:0. Using LLMs for discovery does not resolve the cited lack of theoretical grounding. Generic praise of capabilities is inadequate evidence. |
| Reduce heat exposure and building energy demand | 149 | 2,409 | 1,240 | 1-7:2 → 1-12:0 → 0-13:2. Two statements about building emissions repeat the same point. No tested intervention. |

Both first choices fail my qualitative review. Candidate counts measure search activity. They give no estimate of useful ideas. The titles and IDs in the receipts allow these judgments to be challenged.

### Three possibilities for Cross Engine

1. **Remember what has already been tried.** Reopening the evaluation slot put 2-11:1 → 4-2:0 → 2-19:0 first ([trace](checks.json)). BioDisco describes a refinement and temporal evaluation gap. The second source proposes combining reports, organizational memory and previous hypotheses. Asterism motivates linking observations into theories. Its sentence supplies no benchmark. I derived and implemented a smaller test of memory below. Next store the precise claim, supporting passages, rejected assumption, observed failure and evidence needed to retry. Test whether the engine repairs failures on unseen problems under identical evidence budgets. A renamed claim counts as a repeat.
2. **Offer different ways to connect ideas.** The early run 4-19:1 → 4-3:1 → 4-8:2 linked two descriptions of the Combinator and a finding about using many relations. I used the third observation to test a relation-balanced ordering. Do not count two publications describing one tool as independent confirmation. Next compare blinded ratings of distinct mechanisms at five outputs per question. Reject the change if it only varies labels.
3. **Make each generated claim specify what would disprove it.** A lower-ranked reopened path 2-11:1 → 2-1:1 → 3-17:2 connects the temporal evaluation gap, SciHypo and SciRIGOR. Shared words include “framework” and “introduce”, weak justification. A useful engineering test would bind every prediction to a measurable outcome, comparator, source population and executable check. Perturb units, condition and effect sign separately. Report false support and abstention. SciRIGOR's benchmark existence does not establish fitness for this task.

Prior work includes BioDisco and MAIL. Memory already appears in the project roadmap. No novelty claim. The searches in prior.json are post-run leads, including some original sources, not independent corroboration.

### Scientific application

The revised heat path 0-12:1 → 0-15:2 → 0-4:1 connects unshaded public squares, network selection of green infrastructure and long-term temperature observations. My proposed test is to allocate equal canopy area by pedestrian heat exposure along connected walking routes versus ranking isolated squares by temperature. Compare pedestrian-weighted hot minutes and adjacent cooling electricity separately on withheld heatwaves. Include no-change and random allocation controls. Track diverted foot traffic, night warming and reduced airflow. Station temperatures alone cannot measure pedestrian exposure. The intervention fails the joint objective if either outcome worsens. Related plaza simulation and canopy work already exists. No site experiment was performed.

## What changed after inspection

- [Portfolio](portfolio.py) preserves the original ranking. A second ordering flags high word overlap, requires a plausible need, method and check and collapses duplicate work triples. A third prefers less-used eligible relations. In the full self-run the five checked triples cover two primary relation labels, versus five assigned labels with balancing. Both use eight sources. In heat, eight sources become eleven. These labels can change for the same pair. This is descriptive, not independent evidence of conceptual diversity.
- [Reopening checks](checks.py) revisits the third slot because the initial nearest check often supplies no measurement. It produced 483 self and 487 heat candidates after a post hoc correction for “planning measures”. “Observations” still triggers false positives. The original score orders the first two slots, then eligible checks follow input order. Neither order is a quality probability.
- [Memory](replay.py) compares five distinct unordered first-source pairs per page, with third sources preserved. With only an earlier five-pair memory, one pair was demoted in each full run. Remembering the first page too changes the two-page source count from 9 to 13 in both cases relative to repeating the same page. In self, the mean ranking score falls from 0.320 to 0.302 and all second-page operations are substitutions. Avoiding exact repeats is mechanical. Ordinary pagination also reached 13 sources in both cases and returned exactly the same self page. Keep pagination. Claim-level duplication still needs blind review. This is a replay, not learning.

## Methods and limits

[Engine](engine.py) reuses the existing facet index vocabulary and neighboring spans. Roles are overlapping lexical cues, version is an input hash, and context is one sentence on each side. Use Discovery.search(query, facet) for the indexed views in the receipts. Concept and context use the sentence and neighborhood respectively. Assumptions, transfer, complement and contradiction searches locate cues only. Simple local direction conflicts and required/provided text are candidates for review. Structure checks use shared terminology, without symbolic equivalence, unit or domain validation. Single letters in equation spans are variable candidates. No general entity resolution, coreference or causal identification.

Typed search admits up to 50 per slot by question similarity, adds shared-term relations, retains the best available third slot per ordered pair, and scores by summed query and adjacent sentence cosines. Untyped uses the same role pools and removes edge and check requirements. Both cap paths at three works, with quadratic similarity memory. Truncated sentences remain searchable but excluded from these paths. Raw private JSON preserves every admitted path, predictions, proposed controls, assumptions and weak counterevidence flags. Term matches cannot establish prior art. No paid inference.

The only direct Alien reuse is random_subset_selection in alien_random.py, unmodified function with MIT notice from [source](https://github.com/alejandrohdez00/alien-space-of-science/blob/a55d660de75c99afe9e0948781cdb828fe3798eb/generation/baselines/selection.py). It samples works represented by their best lexical atom. The original paid generation and trained coherence/availability models were not run. See [previous audit](../../../docs/ALIEN_CODE_REUSE.md).

**Chronology diagnostic.** Use reported years through 2024 only for indexing (19 self, 20 heat), then inspect 37 and 15 later records respectively. Four undated records appear only in the full runs. Each arm returns three sources. Random, lexical, BGE-small, free and typed all produced zero later matches for joint occurrence of the first two selected bigrams. This brittle check has no validated positive labels. Query selection and modern encoders can leak future information. The three retrieval controls produce no hypotheses. No matched standalone LLM, conventional RAG, independent expert assessment, calibrated novelty or blind discovery comparison was completed. Original registered work and Claude jobs are outside this experiment.

## Run locally

Use Python 3.12, NumPy, SciPy, scikit-learn and the [optional BGE environment](../pilot/README.md). From this directory supply authorized JSON arrays of records with unique string id, title, abstract string, url and integer year or null. For the exact acquisition layout, collect.py expects set0.json through set4.json with query and docs fields, and writes source manifests in the current directory. Use a fresh copy. Provider results can change. Raw text is local only.

```bash
python run.py /tmp/heat.json 'Reduce urban heat exposure while reducing building energy demand' /tmp/proposals/heat --encoder /tmp/bge.onnx /tmp/bge.json
python run.py /tmp/self.json 'Improve Cross Engine generation of diverse scientifically grounded hypotheses from multiple scientific papers' /tmp/proposals/self --encoder /tmp/bge.onnx /tmp/bge.json
python portfolio.py /tmp/proposals
python checks.py /tmp/proposals
python replay.py /tmp/proposals
```

Output directories must be new. The follow-up scripts expect both early and full results. Use at least three unique works with usable sentences in each split. Omit --encoder for sparse-only development runs. Runtimes in the receipts include competing CPU jobs.
