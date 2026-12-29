# Learning test: can a trained model pick future links better than simple rules?

**Fixed on 29 December 2026, before the data was downloaded or any result was seen.** Separate from Study 1, whose data and verdict are not touched.

## Question
Study 1 used a fixed formula. If a model *learns* from which past links researchers went on to study, does it pick new links better than simple rules do?

## Data
- Every English OpenAlex article with an abstract, 2000–2019, in economics (field 20) and transport (subfield 3313): about 795,600 papers. Only id, year and keywords are used.
- **Concepts:** keywords on at least 20 papers and at most 5% of papers up to the cut-off year.
- **Candidate:** two concepts never tagged on the same paper in these fields up to the cut-off, where neither name contains the other.
- **Later studied ("hit"):** at least 2 papers in the next five years carry both tags. This is co-tagging, not proof that the relationship was studied.

## Time split
| Stage | The model sees papers up to | It must predict |
|---|---|---|
| Development: train | 2004 | 2005–2009 |
| Development: choose the model | 2009 | 2010–2014 |
| Final: train | 2009 | 2010–2014 |
| **Final: test, once** | **2014** | **2015–2019** |

2020 onwards is not used. Starting concepts ("anchors") are split at random into separate train, development and test groups. Anchors have at least 50 papers in the latest five years.

## Methods compared
Each method ranks possible partners for an anchor.
- **Learned:** logistic regression or gradient boosting on counts, growth, shared neighbours, path strength and similarity. The choice is made on development data only.
- **Simple rules:** popularity (recent paper count), growing popularity, similarity (cosine of keyword co-occurrence vectors), graph path strength (2-hop, as in Study 1's G), and shared neighbours (Adamic-Adar).

## Pass mark
Both gates must be met against **every** simple rule.
1. **New to everyone.** 100 test anchors. Remove any pair co-tagged on any OpenAlex work, in any field, up to 2014. Score the top 10 left: the share co-tagged on at least 2 works anywhere in 2015–2019. The learned model must be at least **20% better in relative terms**, and the 95% interval of the paired difference must be above zero.
2. **Not just popularity.** Up to 300 test anchors. Pair each hit with a non-hit partner of nearly the same recent paper count. The learned model must put the hit first more often than every simple rule does, with the 95% interval of the difference above zero.

Intervals: 10,000 bootstrap resamples over anchors, seed 20261229.

## Stopping rule
- **Either gate fails:** stop. No tuning and no second try on 2015–2019.
- **Both pass:** the learned ranking is worth a further preregistered study. That would not show that the ideas are good.

## Also reported
Top-10 hit rate within the two fields, hit rate for random picks, results by field, and a shuffled-label check on development data (it should be near random).

## Known limits
- OpenAlex's keywords come from today's tagging system, applied to old papers, so some hindsight can leak in. It affects all methods.
- Similarity uses keywords, not abstracts, so it is not identical to Study 1's similarity measure.
- Predicting future links is an established field. Passing would not be a new method in itself.
- Cost: free OpenAlex allowance only, under the $0.90 daily cap.

## Running log
- **29 Dec:** all data downloaded ($0.40). Development chose logistic regression. Final model and test anchors frozen (`frozen.json`) before any 2015–2019 outcome was read.
- **29 Dec:** the worldwide newness download reached the $0.90 daily cap with 50 of 200 windows saved. Only the download code changed after freezing, so that a stopped download keeps its finished pages. Models, metrics and pass marks are unchanged.
- To resume: `python3 backup.py restore`, then `python3 run.py world` (repeat daily until 200 of 200), then `python3 run.py test`.
- **29 Dec, second round of methods (owner request).** No 2015–2019 outcome has been looked at. Five new methods were compared on the 200 development anchors (`explore_select.json`). Best: `rich_logistic`, the same logistic regression with extra features (recent-years graph, longer paths, within-anchor ranks).
- **Rule set before confirming:** it goes to the final test only if, on 400 development anchors never used before, it beats every simple rule by at least 20% in top-10 hit rate and on the matched-popularity comparison, with both 95% intervals above zero.
- **29 Dec, confirmation on 400 fresh development anchors (`explore_confirm.json`): not met, so `rich_logistic` does not go to the 2015–2019 test.**
  - Top-10 hit rate 31.8%, against 26.0% for the best preset simple rule (graph path): +22% relative, difference +5.8 points, 95% interval +4.4 to +7.2. This part passed against every simple rule.
  - Matched-popularity comparison against graph path: +0.003, interval −0.001 to +0.007. This part failed.
  - The gain also shrank from +29% on the anchors used to choose it, as expected after picking the best of five.
  - The locked first model and the scheduled 2015–2019 test are unchanged.
- **29 Dec, order of the final test changed (owner asked for a new timeline and method).** Gate 2 needs no worldwide data, and failing either gate fails the test. So gate 2 is run first, once. If it fails, the test is closed as failed and gate 1 is not completed. If it passes, the gate 1 download continues as planned.
- **29 Dec: test 1 closed. FAILED at gate 2** (`results_gate2.json`, 300 topics, 2015–2019). At matched popularity the learned model beat four simple rules but tied with graph path: −0.001, 95% interval −0.006 to +0.004.
  - Reported, not counted: within the two fields its top-10 hit rate was 22.5%, against 19.9% for graph path (+2.6 points, interval +1.0 to +4.2, or +13% relative) and 0.2% for random picks.
  - Gate 1 was not completed, because it could no longer change the outcome.
  - The owner asked for a new timeline and method: see `PROTOCOL_2.md`.
