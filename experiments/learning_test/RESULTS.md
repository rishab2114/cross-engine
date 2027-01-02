# Learning tests: everything in one place
Can a method learn from old papers which topics researchers will combine next? Rules were fixed before each result. Failures are kept.

| Test | What was asked | Verdict | Main numbers | Record |
|---|---|---|---|---|
| 1 | 2 fields, 2015–2019 | **Failed** | Tied with graph path at equal popularity | [1](PROTOCOL.md) |
| 2 | Same fields, 2020–2024 | Passed | Top 10: 20.8% vs 16.0% for the best simple rule | [2](PROTOCOL_2.md) |
| 3 | 25 new fields | Passed | 20.3% vs 14.8%; won 20 of 25 fields | [3](PROTOCOL_3.md) |
| 4 | Papers to 2008, links to 2020, across fields | Passed | 54.7% vs 48.0% | [4](PROTOCOL_4.md) |
| 5 | Rebuild real 2020 papers from 2008 | **Failed**, 2 of 3 marks | Current engine 50.6% (guessing is 50%); learned 80.7%, title rule 81.3% | [5](PROTOCOL_5.md) |
| 6 | Same, from 2015 | **Failed**, 2 of 3 marks | Current engine 50.0%; learned 85.8%, title rule 86.2% | [6](PROTOCOL_6.md) |
| 7 | Learned and title rule merged | Passed | Merged 86.5% vs 84.9% | [7](PROTOCOL_7.md) |
| 8 | 10,000 random papers from 174,462 | **Merged failed**, 3 of 4 marks | Learned alone beat all 12 simple rules on all 4 measures (seen after the verdict) | [8](PROTOCOL_8.md) |
| 9 | Public benchmark (Science4Cast), ten published methods | **Third of 11** | Mean AUC 0.922; best published 0.953 and 0.936; baseline 0.882 | [9](PROTOCOL_9.md) |
| 10 | How many years ahead? 1 to 20 years from six starting years | **Passed, 1 to 15 years** | 5 years: 53.9% vs 41.7%. Ahead at 20 years too, but below the 10% mark | [10](PROTOCOL_10.md) |
| 16 | Does it fit this topic, or only name trends? | **Passed**, 5 of 5 marks | Hits beyond trends: 47.8 vs 41.8 for the best of 54 rivals. A half-corrected score halves the repeats | [16](PROTOCOL_16.md) |

![Top 10 by test](charts/1_top10_by_test.png)

![Picking the real partner, test 8](charts/2_real_partner_test8.png)

![Public benchmark](charts/3_public_benchmark.png)

![Years ahead](charts/4_years_ahead.png)

## What we found
- **The lead over simple rules is reliable from 1 to 15 years ahead**, largest at 5 years. It cannot say in which year a link will come.
- **Most hits are specific to the topic**, not just trends (test 16). It still does not explain why two topics belong together.
- Learning helps most with the **top 10 list**: clearly ahead of every simple rule in tests 2 to 8.
- At picking **one exact partner** the lead over the best rule is small, about 1 point in test 8.
- The **old engine method (G) is at chance** on real 2020 papers. With the standard question it suggests almost the same pairs for every topic.
- On a public benchmark our method **beats eight of ten published methods but loses to the top two every time**.
- The 2024 lists still repeat trends such as COVID-19 and ChatGPT, less than before.
- Merging is not better overall than the learned method alone.

## Mistakes found and corrected
- Test 5's "17% new and combined" for G came from two repeated pairs.
- "Mostly place names" was overstated: 11.6% of the merged top 10.
- Tests 5–7 matched partners on tag popularity only, which flattered title rules. Test 8 added a fairer check.
- "It mostly names trends" (2 January) went too far; test 16 shows most hits are specific.
- "Merged is the best all-rounder" (test 7) did not hold up in test 8.

## Limits
- Combined later does not mean a good idea. **No person has judged the ideas.**
- OpenAlex's present-day tags are applied to old papers. Tests 5–8 reduce this by using titles, but do not remove it.
- Most top ideas were not combined: about 7 in 10 in test 8.

Charts are drawn from the saved result files: `python3 charts.py`. Raw downloads and trained models from tests 4 to 9 are too large for the repository; the code rebuilds them.

## Decision log

### 2 January 2027 · Forecast range and scale

The owner approved the full programme below. Prioritise measuring how many years ahead the learned method reliably predicts first links between topics before developing another model. Test 8's learned-only advantage was exploratory. Freeze that recipe and preregister the evaluation rules before scoring Test 10.

| Test | Approved work | Status at decision |
|---|---|---|
| 9 | Check all 18 Science4Cast comparisons. Reconcile the published preferential attachment formula with ours and document the maximum AUC gap of 0.030. | **Complete.** Published formula adds counts, ours multiplied them; rebuilt exactly, the gap is 0.0034 |
| 10 | Forecast 1, 2, 3, 5, 7, 10, 15 and 20 years ahead from multiple historical cutoff years with full follow-up. Treat 20 years as exploratory. | **Complete.** Reliable from 1 to 15 years; 20 years is exploratory |
| 11 | Scale from the 10,000-case reference to random samples of 50,000, 100,000, 500,000 and 1 million eligible paper cases. Record any shortfalls. | Planned |
| 12 | Estimate ranges separately for AI, mathematics, physics, materials science, economics, engineering and other eligible fields. | Planned |
| 13 | Compare with preferential attachment, common neighbours, Adamic–Adar, resource allocation, Node2Vec, GraphSAGE, temporal graph networks, boosted trees, scientific text embeddings and Science4Cast leaders where comparable. Match historical inputs and tuning budgets. | Planned |
| 14 | Confirm the selected range once on an independent historical holdout reserved before development. | Planned |
| 15 | Timestamp and freeze prospective predictions, scoring rules and evaluation dates before outcomes occur. | Planned |

Measure whether a first link occurs by each horizon separately from how accurately we predict its year. Track ROC AUC, precision–recall AUC, top-10 and top-100 hits, exact partner rank and margins over the strongest eligible baseline. Audit leakage from modern tags and account for repeated topics, overlapping papers and forecast windows in uncertainty estimates.

Before scoring, specify the primary metric, minimum useful gain, multiplicity correction and consistency required across cutoff years. Report the horizon with the largest reliable gain, the consecutive tested horizons meeting the reliability criteria, and the furthest horizon actually evaluated. Show failures and gaps. No reliable year range has yet been established.

### 2 January 2027 · Engine command

The owner asked for the switch. `discover learned` is now the main command and `discover merged` keeps the older score. First look at its 2024 list for "traffic congestion": ChatGPT, COVID-19 vaccination, metaverse. These are likely future links, not insightful ideas.

### 2 January 2027 · Does learning narrow the choices?

The owner asked whether learning limits the choices or teaches how to make connections. Checked on top 10 lists for 200 random topics as of 2024 (`narrow_check.py`, no outcomes used):

| Method | Different partners among 2,000 picks | Share taken by the 20 commonest partners |
|---|---:|---:|
| **Learned** | 779 | **35%** |
| Merged | 1,016 | 13% |
| Shared neighbours | 1,035 | 10% |
| Path | 1,792 | 4% |
| Similarity | 1,730 | 3% |
| Random | 1,958 | 2% |

**It narrows them.** COVID-19 vaccines is in the top 10 of 60 of the 200 topics, ChatGPT in 39. The method is rewarded for what becomes common, so it favours fast-growing partners. Nothing is removed from the full list, but a person reading the top 10 sees the same trends again and again. It learns which pairs tend to get linked, not why two topics belong together. A high score in tests 2–10 must not be read as learning to make connections.

2024 is an extreme year for this because of COVID-19 and ChatGPT. Earlier years were not checked.

### 2 January 2027 · Correction to "does learning narrow the choices?"

The numbers above stand, but the conclusion went too far. It said the method learns which pairs get linked and hinted that it mostly names trends. On a fairer exam where trends earn nothing (practice run, 1994), 42.0 of its 47.5 hits remain, against 30.5 for the best simple rule. The 20 commonest partners took 9% of places in 1994, not the 35% seen in 2024, which COVID-19 and ChatGPT inflate. Whether this holds on unseen topics is [test 16](PROTOCOL_16.md).

**Result of test 16:** passed on unseen topics. In the 2024 lists, the 20 commonest partners now take 10% of places instead of 35%, with 1,487 different partners in 2,000 picks instead of 779. `discover learned` uses this score.
