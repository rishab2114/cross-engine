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
