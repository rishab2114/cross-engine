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
### Final result, 1 January 2027: FAIL (two of three marks, the same as test 5)
1,335 fresh 2020 papers, scored once. `test6/final.json`

| | Real partner beats similar random ones (chance 50%) | Top 10 combined by at least 2 works in 2016–2020 |
|---|---:|---:|
| Current engine G (400 cases) | 50.0% | not comparable |
| G without its similarity limit (400 cases) | 67.5% | – |
| Shared neighbours, tags | 79.9% | 18.8% |
| Shared neighbours, titles | **86.2%** | 19.0% |
| New method, titles only (side result) | 87.1% | 24.0% |
| **New method L (the one tested)** | 85.8% | **27.3%** |

1. Beats the current engine: **yes**, +35.7 points (33.6 to 37.6).
2. Beats all 12 simple rules at picking the real partner: **no**. Against shared neighbours on titles: −0.4 (−1.2 to +0.4). Path on titles +0.4 and spread on titles −0.1 are also ties.
3. Beats all 12 simple rules on the top 10: **yes**, by +8.3 points (7.2 to 9.4) over the best one.

**What this means**
- Two cut-offs, two separate sets of papers, same answer: L makes a better top-10 list, and does not pick one paper's partner better than counting shared neighbours on titles. With 1,335 cases the interval is narrow, so this is a real tie and not a lack of data.
- The title-only model is ahead of all six title rules here on both measures (+0.9, 0.3 to 1.6, over the best one at picking the partner). It was not the method under test, the gap is small, and the same comparison was a tie in test 5 (+0.7, −0.7 to 2.2).
- The exact partner is in L's top 100 of about 39,000 in 12.1% of cases (shared neighbours on titles: 14.8%). Test 5 had 4.4%, but on different papers.

**New flaw found in the current engine: it nearly ignores the topic.** With the standard question, one generic pair ("mixed methods + new product performance") was suggested for 352 of 400 topics. The question's fixed words ("research", "methods", "improve") outweigh the topic's name.
- Side check after the verdict (`question_check.py`, 120 cases): asking with the topic's name alone raises the different pairs from 234 to 1,096 of 1,200.
- It does not rescue the engine: the real partner is still among its 1,000 considered concepts in 0.8% of cases, and G still scores 49.6% against random partners. Mark 1 does not depend on the wording.
- This was seen with titles only and 26 fields. Study 1 used abstracts and two fields, so it may have been affected less; that has not been checked.

**Limits:** as in test 5. Titles without abstracts for G, modern tag vocabulary, and "combined later" does not mean "good idea".

**Recheck** (`recheck5.py` with `LT_CUTOFF=2015`): all 1,335 pairs have no joint work before 2020 and are joined by their own paper. Headline numbers match. New random partners: L 85.5%, shared neighbours on titles 85.8%. Same conclusion. In `final_engine.json` the field `already_linked_by_2008` means "by the cut-off", here 2015.
