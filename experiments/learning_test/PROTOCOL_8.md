# Learning test 8: the merged method on a much larger, random pool
Owner's request, 1 January 2027: "Do more test increase the pool and check randomly".

## Nothing is trained or tuned
The merged score is frozen as in test 7 (50/50, papers up to 2015). The two models already saved in tests 6 and 7 are reused. Each topic is scored by the model that did **not** train on it, so all topics can be tested.

## The pool
- Real papers of **2016, 2017, 2018, 2019, 2021, 2022, 2023 and 2024**. None was used as a case before; 2020 is left out because tests 5–7 used it.
- A paper counts if its own title names a topic of its own field and a topic of another field, and **no work in any field had joined the two in any earlier year**.
- One pair per paper, no pair twice, then a **plain random draw of 10,000**. There is no limit per topic, year or field.

## Checks against random (both must hold)
1. **Similar popularity:** the real partner against 20 random partners about as common (as in tests 5–7).
2. **Shuffled papers:** the real partner against partners taken from five other random papers of the same draw. These are topics that real papers did use, only with the wrong topic.
Also reported: against 200 completely random partners.

## Top 10
2,000 random topics that were not test topics in tests 6 or 7. Hit: combined by at least 2 works in 2016–2020.

## Pass marks (fixed before any result)
Intervals are 95%, resampling topics. The merged score must
1. beat all 12 simple rules in check 1,
2. beat all 12 simple rules in check 2,
3. beat all 12 simple rules on the top 10,
4. be ahead of the best simple rule in at least 6 of the 8 years (check 1).

Results by field are reported and are not a mark. The old engine G is not run again: it was at chance in tests 5, 6 and 7 and is slow. A partner the method cannot reach counts as a coin flip.

## Running log
- **1 Jan:** 4,654,732 title pairs of two known topics from different fields; 193,950 where no work had joined them before; pool of **174,462 papers**, 10,000 drawn. A technical trial (300 cases, other random partners) checked speed only; its scores were not looked at and were deleted.

### Final result, 1 January 2027: FAIL (three of four marks, mark 2 missed narrowly)
10,000 random papers on 6,966 topics, scored once. `test8/final.json`

| | Real vs similar random (check 1) | Real vs shuffled papers (check 2) | Real vs any random topic | Top 10 combined 2016–2020 |
|---|---:|---:|---:|---:|
| Chance | 50% | 50% | 50% | 0.9% |
| Shared neighbours, tags | 78.5% | 74.8% | 80.6% | 20.6% |
| Shared neighbours, titles | 87.4% | 76.3% | 88.6% | 20.2% |
| Path, titles | 86.9% | 80.6% | 88.3% | 11.9% |
| Learned method L alone | 88.5% | **81.6%** | 89.7% | **31.5%** |
| **Merged (the one tested)** | **89.6%** | 80.2% | **90.6%** | 28.1% |

1. Similar popularity: **yes**, +2.2 over the closest rule (2.0 to 2.4).
2. Shuffled papers: **no**. Path on titles is ahead by 0.4 (0.0 to 0.7). The merged score beats the other 11.
3. Top 10: **yes**, +7.5 over the closest rule (6.7 to 8.3).
4. Years: **yes**, ahead of the best rule in 8 of 8. By field: ahead in all 26, though one (biochemistry and genetics) is a near tie.

### What the larger pool showed
- **The signal is real and steady.** Against shuffled pairings the real partner wins about 80% of the time.
- **Check 1 flatters title rules.** Partners were matched on tag popularity only, and real partners were picked because titles name them. So the plain popularity of a word in titles already wins 74.1% there, against 53.2% in check 2. Check 2 is the fairer one. The title rule's near ties in tests 5–7 came partly from this.
- **The learned method alone is the better all-rounder** (`learned_check.py`, after the verdict, not a mark). It beats all 12 simple rules on all four measures: +1.1 (0.8 to 1.4), +1.0 (0.6 to 1.4), +1.1 (0.8 to 1.4) and +10.8 (10.0 to 11.7) over the closest rule. The merge gains 1.1 points on check 1 but loses 1.4 on check 2 and 3.4 on the top 10, because it inherits the title rule's leaning towards popular words.
- So test 7's conclusion, that merging is the better choice, does not hold up. It rested on check 1 only.

### Limits
- The learned-alone finding was made after seeing the results. The method itself was fixed in test 5 and the margins are far from zero, but it was not the method under test.
- Finding the one exact partner is still hard: the merged score puts it in the top 10 of about 39,000 in 1.6% of cases, top 100 in 9.3% (learned alone: 1.3% and 8.0%).
- Topics of tests 6 and 7 can reappear here with other papers and partners. Every case is new, but not every topic.
- Modern tags, titles only, and "combined" does not mean "good idea", as before.

**Recheck** (`test8.py recheck`): 400 random cases checked with separate plain code: none joined in an earlier year, all 400 joined by their own paper. Second full scoring with new random partners: merged 89.6% / 80.1% / 90.6%, learned alone 88.4% / 81.5% / 89.7% (checks 1, 2, any). Marks: True, False, True, True. Path on titles in check 2: 80.5%. Same verdict.
