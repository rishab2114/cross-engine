# Learning test 6: test 5 again, with papers up to 2015 instead of 2008
Owner's request, 1 January 2027: "Change the range till 2015 instead of 2008". Test 5's result (fail, two of three marks) stands and is not changed by this test.

## What changes
- **Cut-off:** 2015. Everything after it is hidden. The window stays 20 years long: 1996–2015.
- **Learning:** links formed in 2011–2015, seen from 2010 (test 5: 2004–2008, seen from 2003).
- **Later success:** combined by at least 2 works in 2016–2020. That is 5 years instead of 12, so top-10 rates are **not comparable** with test 5.
- **Fresh papers:** test topics come from groups 0–4, whose 2020 papers were never scored. Training topics come from groups 5–9, so no topic is in both.
- **Current engine:** the unchanged code on 600 articles per field per year, 2002–2015, run on the first 400 cases in shuffled order, because it is slow. The new method and the simple rules are scored on all cases.

## What stays the same
The method (L, `both_logistic`, same features and settings), case selection (both topics named in the 2020 paper's own title; no joint work in any field up to 2019), 20 random partners of similar popularity, missing abstracts, and the three marks. No practice round is run, so nothing can be tuned to 2015.

## Pass marks (fixed before any result)
All three must hold, with 95% intervals above zero, resampling topics:
1. L beats the current engine G at preferring the real partner over random ones.
2. L beats all 12 simple rules on the same measure.
3. L beats all 12 simple rules on the share of its top 10 combined in 2016–2020.

This is the second try at mark 2, with L unchanged. If it passes here after failing in test 5, both results are reported together.

Pairs linked for the first time in 2020 stayed unlinked through 2016–2019 as well, so a later cut-off need not make them easier to find.

## Running log
