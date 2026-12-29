# How prior-art matching changes the evaluation of AI-generated research ideas

*Working manuscript, corrected 29 December 2026. First drafted by Codex at `f86c85d` from the registered study and Claude's December short report. All match labels come from AI judges. No person has checked them.*

## Abstract

Retrospective benchmarks for research idea generators often count a proposal when no earlier paper studies a selected concept pair and a later paper does. We compared graph-path-assisted generation with retrieval and brainstorming on 40 economics and transport questions, with 400 ideas per method. The primary rule assigned 15 and 11 hits respectively, a paired difference of 1.0 percentage point (95% CI −2.0 to +3.75, p = .43), so we detected no advantage for graph paths. Two other methods scored significantly higher than graph paths under the primary rule: pairwise generation (by 6.75 points, p = .002) and retrieval with a co-occurrence filter (by 7.5 points, p < .001). Both differences reversed under a stricter matching rule, so by our preregistered standard they are inconclusive. In an exploratory breakdown, for 45 of the 81 graph hits under the strict rule, two model judges both identified an earlier study but pointed to different papers. The rule treated those cases as having no qualifying earlier match. When only the later-match rule was made strict, graph paths stayed behind both methods. The case suggests that prior-art exclusion and later confirmation need separate checks.

## 1. Study question and design

Graph paths may suggest connections between concepts that never appear together in a sampled corpus. Our preregistered primary comparison asks whether those proposals have a higher retrospective match rate than proposals from retrieval followed by brainstorming. The study used a 60,000-paper economics and transport corpus from 2000–2019, 40 questions, five methods and ten slots per method-question pair. The unit of uncertainty in the primary comparison was the question. The five methods were graph paths (G), pairwise generation without path strength (P), retrieval and brainstorming (R), retrieval with a co-occurrence filter (RN), and popularity (B). Full rules, amendments and generation/measurement receipts are linked in the registered report. [Registered results](https://github.com/rishab2114/cross-engine/blob/461ee05c3f3c6ebd958b325241cd7118b09c93f3/results/MAIN_RESULTS.md)

A counted hit required the pair to pass the early-window exclusion and have a qualifying later-window paper during 2020–2024. The primary rule uses a first model judge. S1 requires both judges to find a match. S2 requires agreement on the same paper and a verified quote. The judgments concern whether a paper studies the pair. A separate audit of the smaller pilot found that 2 of 35 later pair matches tested the proposed hypothesis. [Sensitivity audit](https://github.com/rishab2114/cross-engine/blob/461ee05c3f3c6ebd958b325241cd7118b09c93f3/results/MEASUREMENT_SENSITIVITY.md)

## 2. Registered results

| Match rule | G | P | R | RN | B |
|---|---:|---:|---:|---:|---:|
| Primary | 15 | 42 | 11 | 45 | 14 |
| S1 | 47 | 49 | 40 | 54 | 41 |
| S2 | 81 | 52 | 82 | 72 | 82 |

Each cell is a count out of 400. The primary graph-minus-retrieval difference was +1.0 percentage point (paired 95% CI −2.0 to +3.75, p=.433). At the question level graph led on ten, trailed on seven, and tied on 23.

Differences below are in percentage points, with paired 95% intervals.

| Comparison | Primary | S1 | S2 |
|---|---|---|---|
| G − R (registered primary test) | +1.0 [−2.0, +3.75], p = .433 | +1.75 [−3.0, +6.5], p = .348 | −0.25 [−6.5, +6.0], p = .813 |
| G − P | **−6.75 [−10.5, −3.0], p = .002** | −0.5 [−4.5, +3.5], p = .879 | **+7.25 [+2.25, +12.0], p = .011** |
| G − RN | **−7.5 [−11.25, −3.75], p < .001** | −1.75 [−7.5, +3.75], p = .683 | +2.25 [−4.0, +8.75], p = .603 |

Under the registered rule, graph paths therefore scored significantly below P and RN. RN also beat B by 7.75 points (Holm-adjusted p < .001). All three of these differences change sign under S2, and the preregistered interpretation treats such comparisons as inconclusive. Ranking integer hit counts instead of rates changes no significance decision.

## 3. Why the order changes

Applying the strict same-paper rule to the early window dismisses a prior study whenever the judges support the pair using different papers. Of the graph's 81 S2 hits, 45 had this pattern. Another 30 had an earlier match from the first judge only. The remaining six had no earlier match from either judge.

Being strict only about later work does not flip the order. With the primary rule kept for earlier work and S2 applied to later work, graph paths stayed below P (−3.75 points, p = .004) and RN (−5.0 points, p = .001), and level with R (0.0, p = .77). This suggests that graph paths may really be behind P and RN, and that S2 is a poor test of whether something is unstudied. With S1 for earlier work and S2 for later work, neither gap was significant.

We chose these analyses after seeing the results and did not correct for multiple tests. They do not replace the registered verdict, which is inconclusive. [Post hoc decomposition](https://github.com/rishab2114/cross-engine/blob/461ee05c3f3c6ebd958b325241cd7118b09c93f3/paper/SHORT_REPORT.md)

All pairs generated by G, P, RN and B were absent from the sampled corpus. The wider measurement search nevertheless found earlier work for at least 50–89% of ideas in those arms. These are lower bounds because the earlier-window search could stop when no qualifying later match was found. Corpus-level co-occurrence absence therefore provides a weak proxy for absence of prior research.

## 4. Separate experiments on whether proposals are useful

These experiments are exploratory, and some remain on an unmerged branch. The work tested several points in the path from a source passage to a proposed method. The atom pilot exposed presentation sensitivity and incomplete quotation visibility. A different historical test recovered 59 later combinations with Alien coherence and 45 with our graph-plus-factorization ranking at 1,000. In 42 of the 45 recovered combinations, all constituent pairs already appeared before the cutoff. In a bounded cache and bin-packing trial, neither representation led the model to a rule better than the fixed domain rule: both kept that rule on all 30 evaluation cases. A nine-output pilot of question generation with a 0.5B model produced no usable two-source design in an unblinded author reading. None of these experiments shows that the system proposes useful ideas. Together these results motivate evaluating the *proposed question* and any executable consequences separately from combination recovery. They use different inputs, budgets and outcomes. [Composition pilot](https://github.com/rishab2114/cross-engine/blob/461ee05c3f3c6ebd958b325241cd7118b09c93f3/experiments/phase2/composition_2b/REPORT.md) · [Historical and executable comparisons](https://github.com/rishab2114/cross-engine/tree/53adc4a01e71c41f6bfb149939ac9c485f45beef/experiments/phase2/discovery_benchmark)

## 5. Independent verification and limitations

A 100-item blinded packet samples disputed and same-paper matches. Independent human adjudication is pending in the latest review. The sample examines a targeted subset of retrieved judgments. It cannot estimate missed retrieval, ordinary-list precision or novelty across the corpus. Reviewers should receive only the blinded HTML or CSV. Results, when available, belong in a clearly labeled exploratory section. [Review protocol](https://github.com/rishab2114/cross-engine/blob/461ee05c3f3c6ebd958b325241cd7118b09c93f3/experiments/human_check/README.md)

Generalization is limited by two fields, a small question set, models with knowledge past the cutoff and an unrun main leakage check. Generator and judge share a model family. Simulations put the smallest reliably detectable difference at about 6 points or more, so smaller real differences could have been missed. Citation accuracy and concept popularity were not measured because the paper collection was lost, and setup time was not recorded. The pair-level proxy is narrower than an original, source-supported and testable question. We recommend measuring earlier exclusion and later confirmation separately and evaluating proposals against a fixed domain baseline where they can be executed.

## Related work and submission checks

HindSight and IdeaForecastBench also use later literature, so the retrospective design is not new. Sternlicht et al. (2026, arXiv 2610.02022) show that AI novelty judges are unstable when the prompt changes, which is close to our result. We read these as abstracts and summaries, not full papers. SciMON compares candidates with related literature during generation. Alien learns to score combinations of reusable ideas and reconstruct proposals. Our comparative claim is limited to the demonstrated sensitivity in this benchmark. Claims of novelty require a complete related-work check. Verify author and contribution details, citation metadata, data sharing rights and independent review status before submission. [Claude's source draft](https://github.com/rishab2114/cross-engine/blob/461ee05c3f3c6ebd958b325241cd7118b09c93f3/paper/SHORT_REPORT.md)
