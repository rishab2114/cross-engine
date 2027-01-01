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
