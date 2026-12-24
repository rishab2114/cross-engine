# Which idea generator looks best depends on what counts as "already studied"

*Short report, draft of 24 December 2026. All labels are from AI judges. No person has checked them.*

## Summary
We tested whether following paths through a graph of research papers gives better research ideas than ordinary retrieval followed by AI brainstorming. Across 40 preregistered questions in economics and transport, we found **no detectable difference**. Graph paths scored 3.75% and retrieval 2.75% (difference +1.0 point, 95% CI −2.0 to +3.8, p = 0.43).

Two other methods scored clearly higher than graph paths under the main rule, but the order reversed under a stricter matching rule. By our own preregistered standard, those results are inconclusive. The reversal comes from how each rule decides that an idea was already studied, which may matter to anyone who scores idea generators against later literature.

## What we did
- **Papers:** 60,000 economics and transport articles from 2000–2019, sampled from OpenAlex.
- **Questions:** 40, set by a fixed rule from the most common keywords.
- **Ideas:** each method proposed 10 concept pairs per question, 2,000 in total.
- **Score:** an idea is a hit if no paper up to 2019 studied the pair and a paper from 2020–2024 did.
- **Main test:** graph paths against retrieval, fixed before any ideas were generated.

| Code | Method |
|---|---|
| G | Graph paths between concepts |
| P | The same graph method without path strength |
| R | Retrieval, then AI brainstorming |
| RN | Retrieval, brainstorming, then removal of pairs that co-occur in the 60,000 papers |
| B | Popular concepts paired by a formula, with no AI |

A first AI judge decided whether a retrieved paper studied the pair. A second, stricter judge then checked those matches. This gave three preregistered rules:
- **Primary:** the first judge's verdict.
- **S1:** both judges must find a match.
- **S2:** both must find it in the same paper, with a verified quote.

## Results
| Hit rate | G | P | R | RN | B |
|---|---|---|---|---|---|
| Primary | 3.75% | 10.5% | 2.75% | 11.25% | 3.5% |
| S1 | 11.75% | 12.25% | 10.0% | 13.5% | 10.25% |
| S2 | 20.25% | 13.0% | 20.5% | 18.0% | 20.5% |

Under the primary rule, P beat G by 6.75 points (p = 0.0025) and RN beat G by 7.5 points (p = 0.0006). Under S2, G beat P by 7.25 points (p = 0.011), and the gap between G and RN was +2.25 points (p = 0.60).

## Why the order flips (post hoc)
A stricter rule does two opposite things. It makes a *later* match harder to earn, which lowers scores. It also makes an *earlier* match easier to dismiss, which raises them. The second effect was larger.

**Many strict-rule hits were doubtful.** For 45 of G's 81 hits under S2, both judges had found an earlier study of the pair. They cited different papers, so S2 treated the pair as unstudied.

| S2 hits | G | P | R | RN | B |
|---|---|---|---|---|---|
| Total | 81 | 52 | 82 | 72 | 82 |
| Both judges found an earlier study, in different papers | 45 | 13 | 49 | 18 | 52 |
| Only the first judge found an earlier study | 30 | 18 | 27 | 28 | 20 |
| Neither: no earlier match | 6 | 21 | 6 | 26 | 10 |

**Being strict only about later matches does not flip the order.** We kept the primary rule for earlier work and applied the strict rules to later work alone:

| Later-match rule | G − P | G − RN | G − R |
|---|---|---|---|
| Primary | −6.75 (p = 0.0025) | −7.5 (p = 0.0006) | +1.0 (p = 0.43) |
| S1 | −4.5 (p = 0.0013) | −4.75 (p = 0.002) | 0.0 (p = 0.56) |
| S2 | −3.75 (p = 0.0039) | −5.0 (p = 0.0014) | 0.0 (p = 0.77) |

This suggests that S2 is a poor test of whether something is unstudied, and that G may really be behind P and RN. We looked at these combinations after seeing the results and did not correct for multiple tests. **They do not replace the preregistered verdict, which is inconclusive.** With S1 for earlier work and S2 for later work, neither gap was significant.

A practical suggestion follows: score "was it studied before?" and "was it studied later?" with separate error checks, because a cautious choice for one is a lenient choice for the other.

## A small collection is a weak novelty filter
Every pair from G, P, RN and B was absent from our 60,000 papers. Yet an earlier study was found in the wider literature for at least 85% of G's ideas, 50% of P's, 61% of RN's and 89% of B's. These are minimums: when a pair had no later match, we did not always search earlier work fully.

## Limits
- **AI judges only.** The judges and generators are from the same model family. A repeat run of the first judge agreed 93% of the time (κ = 0.86), which shows consistency, not accuracy.
- **Small differences could be missed.** Simulations put the smallest reliably detectable difference at about 6 points or more.
- **Hindsight.** The AI models were trained on papers published after 2019. We did not run the planned check of what they already knew for the main set.
- **Narrow outcome.** A hit means the pair was later studied. It does not mean the idea was good, or that the specific hypothesis was tested.
- **Missing measures.** Citation accuracy and concept popularity were not produced, because the paper collection was lost. Setup time was not recorded.
- **Reporting change.** A fourth, descriptive rule (S3) could not be settled for 134 ideas. We changed the code to report a range after labelling, but before seeing any result by method.

## Related work
This is a partial list, based on abstracts and summaries, not full papers.
- [HindSight](https://scispace.com/papers/hindsight-evaluating-llm-generated-research-ideas-via-future-mi16m98t4ein) and [IdeaForecastBench](https://arxiv.org/abs/2609.00747) also score AI ideas against later papers, so that design is not new.
- [Sternlicht et al. (2026)](https://arxiv.org/abs/2610.02022) show that AI novelty judges are unstable when the prompt changes. Our result is close to theirs. What we add is a case where the matching rule reverses the ranking of methods, and a breakdown of why. We have not established that this is new.

## Next step
A blind packet of 100 disputed matches is ready for human reviewers (`experiments/human_check/`). It would show which rule deserves more trust. If no reviewer is found by 14 January 2027, this report stands with the limits above.

## Data and code
Receipt: `results/main_final_receipt.json`. Full results: `results/MAIN_RESULTS.md`. Post hoc tables: `python3 experiments/human_check/posthoc.py`. Design and amendments: `prereg/PREREGISTRATION.md`.
