# Learning test 10: how many years ahead?
Approved by the owner on 2 January 2027 (`RESULTS.md`, decision log). **Rules fixed before any test topic was scored.**

## Method: frozen
The learned recipe of tests 5–8 and of the engine command, with nothing tuned: 20-year window, trained once per cut-off on links formed in the five years before it. One score per pair is used for every horizon. Merged is not tested.

## Design
- **Stand in** 1994, 1999, 2004, 2009, 2014 and 2019. **Look ahead** 1, 2, 3, 5, 7, 10, 15 and 20 years. Only full follow-up to 2024 counts, so 20 years has three cut-offs (1994, 1999, 2004), 15 years four, 10 years five, 5 years or less six. **20 years is exploratory.**
- 1,000 random test topics per cut-off. Training topics are never test topics.
- **Locked for test 14:** one topic in five, chosen by a hash (`test10.sealed`), is never used in tests 10–13.
- Pairs: partners from another field, on no work together up to the cut-off. **First link:** the first work, in any field, that carries both.

## Measures
- **Primary: top 10.** Share of a topic's ten best partners that are linked within the horizon.
- **Stricter second question: late links.** Long horizons include early links, so a method that only sees one year ahead would still look good at 20 years. For each window (for example years 11–15), how often is a pair first linked in that window placed above a pair still unlinked at its end (area under the curve within a topic)?
- Also reported: top 10 with at least two works, top 100, AUC, precision–recall AUC, place of the real partners, and whether higher scores mean earlier links (the year itself is not forecast).

## Baselines
Nine simple rules on two views (tags, titles), 18 in all: popularity, attachment, growing, similarity, path, common neighbours, Adamic–Adar, resource allocation, spread. Heavier models belong to test 13.

## A horizon is "reliable" only if
1. the learned method beats **every** one of the 18 rules, intervals above zero, resampling topics and corrected for seven confirmatory horizons (99.3% intervals);
2. the gain over the strongest rule is at least **10% relative** (top 10) or **0.5 points** (late links);
3. it is ahead of that cut-off's own strongest rule at **every** cut-off.

Reported for both measures: the horizon with the largest gain, the unbroken run of reliable horizons from 1 year, and the furthest one tested. Failures are shown.

## Known limits, stated in advance
- OpenAlex's tags are made by present-day software and applied to old papers. Comparing with rules on the same tags limits the effect on the margin, not on the level.
- The cut-offs overlap in papers and topics; topics are resampled as whole units, but years cannot be.
- Keywords had to exist on at least 20 sampled papers, so brand-new topics are not covered.
- Keywords and topics were seen in earlier tests. Test 14 is the independent check.

## Running log
- **2 January 2027, scored once.** 5,933 topic tests (952, 981 and four times 1,000). `test10/final.json`, chart `charts/4_years_ahead.png`.

| Years ahead | Top 10: learned | Best rule | Gain | Late links: learned | Best rule | Reliable |
|---:|---:|---:|---:|---:|---:|---|
| 1 | 16.6% | 11.2% | +5.4 | 85.9 | 82.8 | yes |
| 2 | 29.4% | 20.6% | +8.8 | 85.7 | 82.5 | yes |
| 3 | 39.6% | 28.6% | +11.0 | 85.3 | 82.0 | yes |
| 5 | 53.9% | 41.7% | **+12.2** | 84.8 | 81.5 | yes |
| 7 | 63.0% | 51.3% | +11.8 | 84.3 | 81.0 | yes |
| 10 | 72.3% | 61.9% | +10.4 | 83.5 | 80.2 | yes |
| 15 | 80.7% | 72.7% | +8.0 | 82.5 | 79.3 | yes |
| 20 | 84.9% | 78.4% | +6.5 | 80.9 | 77.9 | exploratory; top 10 gain is 8.3%, **below the 10% mark** |

- **Largest gain: 5 years. Unbroken reliable range: 1 to 15 years. Furthest tested: 20.** The learned method beat all 18 rules at every horizon and every cut-off.
- With links that appear on at least two works the order is the same: 30.6% against 19.2% at 5 years.
- **It cannot tell when.** Scores hardly track the year of the first link (rank correlation 0.18; best rule 0.16).
- The rising hit rate over longer horizons is mostly more time passing. The gain over the rules is the finding.
- **Recount** with separate code from the raw files: 40 topics each at 1999 and 2014, no difference in any cell, no locked topic used (`recheck10.py`).
- After scoring, the yes/no flags for "place" were corrected: lower is better there. No number or verdict changed.
- Not done: the effect of present-day tags on old papers was limited by comparing rules on the same tags, not measured. Confirmation on the locked topics is test 14.
