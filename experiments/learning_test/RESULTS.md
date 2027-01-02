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

![Top 10 by test](charts/1_top10_by_test.png)

![Picking the real partner, test 8](charts/2_real_partner_test8.png)

![Public benchmark](charts/3_public_benchmark.png)

## What we found
- Learning helps most with the **top 10 list**: clearly ahead of every simple rule in tests 2 to 8.
- At picking **one exact partner** the lead over the best rule is small, about 1 point in test 8.
- The **old engine method (G) is at chance** on real 2020 papers. With the standard question it suggests almost the same pairs for every topic.
- On a public benchmark our method **beats eight of ten published methods but loses to the top two every time**.
- Merging is not better overall than the learned method alone.

## Mistakes found and corrected
- Test 5's "17% new and combined" for G came from two repeated pairs.
- "Mostly place names" was overstated: 11.6% of the merged top 10.
- Tests 5–7 matched partners on tag popularity only, which flattered title rules. Test 8 added a fairer check.
- "Merged is the best all-rounder" (test 7) did not hold up in test 8.

## Limits
- Combined later does not mean a good idea. **No person has judged the ideas.**
- OpenAlex's present-day tags are applied to old papers. Tests 5–8 reduce this by using titles, but do not remove it.
- Most top ideas were not combined: about 7 in 10 in test 8.

Charts are drawn from the saved result files: `python3 charts.py`. Raw downloads and trained models from tests 4 to 9 are too large for the repository; the code rebuilds them.
