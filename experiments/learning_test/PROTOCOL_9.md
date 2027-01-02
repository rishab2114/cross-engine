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
