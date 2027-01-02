# Learning test 9: against a public benchmark and other researchers' scores
Owner's request, 2 January 2027: "Compare normal benchmark".

**Benchmark:** Science4Cast (Krenn et al., *Nature Machine Intelligence* 2023; data Zenodo 7882892, code and scores github.com/artificial-scientist-lab/FutureOfAIviaAI). 64,719 AI topics linked when they appear in one paper. Each of 18 versions asks, for 10 million unlinked topic pairs, which will be linked 1, 3 or 5 years later. Score: area under the curve (AUC; 0.5 = guessing, 1 = perfect). Ten published methods, in `test9/published.json`, copied by program from their page.

## Our entry (fixed before scoring)
- **"learned" is the entry**: the same recipe as our learned method (logistic regression on the same graph signals, hard and easy negatives). It is **retrained**, because the topics are different.
- It learns only from the benchmark's own past: the graph *d* years before the start, and what was linked by the start. The answers are never used for training or choice.
- Changes forced by the data: the number of dated links stands in for a topic's paper count; no field or title information, so one view and no field-gap signal; each pair is scored from both sides and summed.
- Also reported, not the entry: boosted trees on the same signals, merged (learned + shared neighbours), simple rules.
- 800 training topics per model, settings as in our earlier tests. No tuning on this benchmark. A first run on past data only was used to check that the code works.

## What will be said
- "Beats method X" only if the AUC is higher in most of the versions X reports. "Best" only if it beats all ten.
- Our own common-neighbours and attachment scores must come close to the published ones, otherwise the comparison is not valid.

## Running log
- **2 Jan:** before scoring, our common-neighbours score was compared with the published one on the six 5-year versions: largest gap 0.005. The setup matches.
- **2 Jan, partial, four of 18 versions (5 years ahead):** learned 0.8324, 0.9142, 0.8464, 0.9571. Better than our simple rules, but below the strongest published methods. The other versions are still running; no verdict yet.

### Final result, 2 January 2027: third of 11, not the best
Learned (our entry), all 18 versions, `test9/final.json`. Mean AUC **0.922**: M1 0.953, M2 0.936, **ours 0.922**, M3 0.918, M4A 0.910, M4B 0.904, M6 baseline 0.882, M7B 0.847, M8 0.808, M7A 0.746 (M5 reports only 13 versions). Mean place by version: 3.8.

- **Beats eight of ten** by the rule above: M3 (13 of 18), M4A (14), M4B (18), M5 (13 of 13), M6 (18), M7A (17), M7B (14), M8 (18).
- **Loses to M1 and M2 in all 18 versions.** So it is not "the best" and not state of the art.
- The lead over M3 is small: 0.004 on average.
- By years ahead it is weakest at 5 years, where M3 is about level.
- Not the entry: merged 0.918. Boosted trees 0.885, unstable on the 3-paper versions, where training examples are few.

**Validity check.** Our common neighbours match the published scores within 0.008 in all 18 versions. Our attachment rule differs by up to 0.030. The published M4A formula was not checked line by line, so it may not be the same rule. Common neighbours is the firmer check.

**Limits.** AI topics only, so this does not test links across fields. Published scores were copied, not rerun. This is our recipe retrained, not the engine's stored model. M1 and M2 were built for this benchmark; ours was not tuned on it.

### Formula audit, 2 January 2027: gap explained and closed
The published code (`all_models/M4`) was read. **M4A adds** the two topics' link counts with repeats; ours multiplied counts without repeats, a different rule. M4B also weights shared neighbours by repeats. Rebuilt exactly (`audit9.py`, `test9/audit.json`): largest gap 0.0034 for M4A and 0.0012 for M4B, over all 18 versions. Our learned method beats the rebuilt M4A in 14 of 18 and M4B in 18 of 18, as before. The ranking does not change.
