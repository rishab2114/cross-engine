# Learning test 7: the learned method and the simple title rule merged into one score
Owner's request, 1 January 2027: "Merge the two engines?" Tests 5 and 6 found each better at a different job. The old engine's own score (G) is left out of the merge because it was at chance in both.

## The merged score (fixed before the final cases are scored)
For one topic, every possible partner gets a percentile rank from the learned method L and one from shared neighbours on titles. The merged score is their plain average (50/50).

## Practice (500 used-up cases of test 6; `test7/dev.json`)
| | Real partner beats similar random ones | Top 10 combined 2016–2020 |
|---|---:|---:|
| L | 85.8% | 28.1% |
| Shared neighbours, titles | 86.1% | 19.5% |
| Merged 25/75 (L/titles) | 87.3% | 24.6% |
| **Merged 50/50** | 87.5% | 25.5% |
| Merged 75/25 | 87.0% | 26.8% |
| Reciprocal-rank fusion | 87.5% | 25.7% |

Four mixes were tried. 50/50 was chosen as the plainest of the best. The merge is expected to **lose** a little to L alone on the top 10; that will be reported.

## Final test (once)
2020 papers of topic groups 5–9, cut-off 2015, leaving out every paper and pair of test 5's groups 7–9. These cases were picked together with test 6's but never scored at this cut-off. L is retrained on topics of groups 0–4, so no topic is in both. The unchanged engine G runs on the first 200.

Same three marks as tests 5 and 6, intervals above zero, resampling topics: the merged score must beat (1) G and (2) all 12 simple rules at preferring the real partner, and (3) all 12 simple rules on the top 10. The comparison with L alone is reported on both measures and is not a mark.

This is the third try at mark 2, with a changed method.

## Running log
### Final result, 1 January 2027: PASS (three of three marks)
970 fresh 2020 papers, scored once. `test7/final.json`

| | Real partner beats similar random ones (chance 50%) | Top 10 combined by at least 2 works in 2016–2020 |
|---|---:|---:|
| Current engine G (200 cases) | 50.8% | – |
| Shared neighbours, tags | 78.1% | 20.9% |
| Shared neighbours, titles | 84.9% | 20.2% |
| Learned method L alone | 85.1% | **29.3%** |
| **Merged** | **86.5%** | 27.2% |

1. Beats the current engine: **yes**, +37.3 points (35.1 to 39.4).
2. Beats all 12 simple rules at picking the real partner: **yes**. The closest is shared neighbours on titles, +1.6 (1.0 to 2.1).
3. Beats all 12 simple rules on the top 10: **yes**. The closest is shared neighbours on tags, +6.3 (5.0 to 7.6).

Against L alone: +1.4 (0.8 to 2.0) at picking the partner, and **−2.1 (−3.4 to −0.9) on the top 10**. The merge is the better all-rounder, not better at everything.

**Limits**
- The gain over the simple title rule at picking the partner is real but small.
- About 73% of the top-10 ideas were not combined by 2 works within five years. The exact partner is in the top 100 of about 39,000 in 14.1% of cases.
- This was the third try at mark 2. The method changed between tries and each used fresh cases, and the interval is well above zero, but it is still a third try.
- These cases were picked in the same draw as test 6's. Topics from groups 7–9 had been used in test 5 at the 2008 cut-off; their papers and pairs were left out.
- As before: modern tag vocabulary, no abstracts, and "combined later" does not mean "good idea".

**Recheck** (`merged.py redraw`, new random partners, top 10 recounted): same conclusion.
- merged first draw 86.5 | new draw 86.9 | top 10 27.2
- both_logistic first draw 85.1 | new draw 85.4 | top 10 29.3
- title_shared first draw 84.9 | new draw 85.3 | top 10 20.2

### Side check: place names (`places_check.py`, `test7/places_check.json`; after the verdict, not a mark)
For some topics the top of the list is countries ("congestion + Japan"). That is a study setting, not an idea, yet it counts as a hit when papers combine them.
- Places fill 11.6% of the merged top 10 on average (L 5.5%, title rule 13.4%).
- With places removed the merged top 10 still holds: 26.6% against 26.9% (760 topics that are not places). It stays ahead of all five simple rules checked, the closest by 6.3 points (5.1 to 7.5).
- Pairs without a place on either side (853): the real partner wins 86.3% against 84.5% for the title rule, +1.8 (1.2 to 2.4).
- So the pass does not rest on place names. The engine command hides them by default.
- Other very general partners remain common ("prevalence", "graphene", "cats"). Nothing filters those.
- The place list is a simple word list. It also hides topics named after a nationality or language ("french literature"), and `--places` shows everything.

### In the engine (experimental)
`discover merged --topic "..."` (`src/discovery/methods/merged.py`). Methods G, P, R, RN and B are unchanged. On six test 7 cases the command gives the same place to the real partner as the test did. It needs the snapshot files, which are not in the repository.
- Linking topics that are place names are not used in the evidence path: two subjects studied in one city are not connected by that.
- Built for papers up to 2024 on 1 January 2027. **First look at two topics ("air pollution", "traffic congestion"): the lists are mixed.** Some entries look worth a question (traffic congestion and autism spectrum disorder, through social interaction). Others look like coincidence (air pollution and goats, through respiratory diseases). This is one reader's impression, not a measurement, and the 2024 version itself is untested: its future has not happened yet.
- "Never combined" means no work in the snapshot carries both tags. A connection described in other words, or missed by the tagging, can still exist.

**Later finding (test 8, 10,000 papers):** the merge is not the better choice overall. The learned method alone does better against shuffled papers and on the top 10. See `PROTOCOL_8.md`.
