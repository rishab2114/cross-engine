# Human check of disputed matches

**Status (24 Dec 2026): ready to send. No person has completed it yet.**

The main-run comparisons flip depending on which "already studied" verdicts are believed. This packet asks a person to settle a sample of those verdicts.

## For the organiser
1. Send each reviewer **only** `packet.html`. It works offline in any browser. `packet.csv` holds the same items for spreadsheet users.
2. Two reviewers are better than one. They should not discuss items.
3. Score the returned files with `python3 experiments/human_check/score.py reviewer1.csv reviewer2.csv`.

Reviewers should not browse this repository first: the model verdicts are in it, and `build.py` can rebuild the key. The packet itself shows no method, time window, rule or verdict.

## What is in it
100 concept pairs, each with the one paper judge J0 called a match. Eleven papers have a title only, as they did for the model judge.

| Why it was sampled | Up to 2019 | 2020–2024 |
|---|---|---|
| Second judge found no match | 30 of 289 | 15 of 310 |
| Both found a match, in different papers | 25 of 300 | 8 of 228 |
| Both agree on the same paper | 15 of 808 | 7 of 778 |

## How it will be read (set before any answer)
Look at the two disputed groups for the period up to 2019:
- **Both at least 70% "yes":** the disputed earlier matches are mostly real, and the primary rule is closer.
- **Both at most 30% "yes":** they are mostly not real, and the strict rule is closer.
- **Anything else:** unresolved.

This is post hoc. It cannot change the registered verdict (inconclusive). It says which rule deserves more trust, not which method is better. It does not test matches that both the search and the judge missed. With 25–30 items per group, shares are uncertain by roughly 16–20 points.
