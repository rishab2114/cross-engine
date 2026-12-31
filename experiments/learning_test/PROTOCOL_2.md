# Learning test 2: new years, new method, one practical question

**Fixed on 29 December 2026, before any 2020–2024 data was fetched for this test.** Test 1 (`PROTOCOL.md`) is closed: **failed**.

## Question
If you take each method's **10 best new ideas** for a topic, does the improved learned model pick more that researchers went on to study in **2020–2024**?

## What changed from test 1, and why
| | Test 1 | Test 2 |
|---|---|---|
| Model learns from | papers to 2009, links made 2010–2014 | papers to 2014, links made 2015–2019 |
| Tested on | 2015–2019 | **2020–2024** |
| Model | logistic regression | the same, plus recent-years graph, longer paths and within-topic ranks (`rich_logistic`) |
| Simple rules to beat | 5 | 6: adds "spread", the strongest simple rule found in development |
| Second gate | ranking of all links at matched popularity | top 10 again, with the most popular quarter of partners removed |

**Stated openly:** the old second gate is dropped after both learned models failed to beat graph path on it. The reason for the change is that a user only sees the top of the list, but this makes test 2 a different and narrower claim. It cannot turn test 1 into a pass. The old measure is not computed in test 2.

## Set-up
- 100 topics drawn at random from the test group of concepts, excluding the 300 used in test 1. At least 50 papers each in 2015–2019.
- **New to everyone:** a pair is removed if any OpenAlex work in any field carries both tags up to 2019.
- **Hit:** at least 2 OpenAlex works in 2020–2024 carry both tags.

## Pass mark (both needed)
1. **Top 10:** the learned model beats all six simple rules, with every 95% interval of the paired difference above zero. It is also at least 20% better, in relative terms, than each of the five original rules (the same margin as test 1).
2. **Not just popular topics:** with the most popular quarter of partners removed (by 2015–2019 paper count), its top 10 still beats all six rules, with every interval above zero.

Bootstrap: 10,000 resamples over topics, seed 20261230. Random-pick hit rate is also reported, from 20 random new pairs per topic.

## Stopping rule
One run. If either gate fails, the learning work stops. If both pass, the claim is only that the ranking finds later-studied links better. Whether the ideas are any good still needs human judges.

## Known limits
- 2020–2024 was also Study 1's outcome window, in the same two fields. Study 1's results were known when this was designed. They did not tune this model, but the period is not fully fresh to us.
- Hits are shared keywords, not proof that a relationship was studied. Keywords come from today's tagging system.
- Development gains were +22% over graph path and +19% over "spread" within the two fields. Performance on pairs new to all of OpenAlex has not been measured before.
- Free allowance only, $0.90 daily cap.

## Running log
- **29 Dec:** model trained on papers to 2014 and links made 2015–2019; model and 100 topics frozen (`test2_frozen.json`). No 2020–2024 data fetched for this test. Next: `python3 test2.py before` (repeat daily until 100 of 100), then `outcomes`, then `test` once.
- **30 Dec, 00:26 UTC:** the "before" download stopped with 8 of 100 topics done and 10 part-done, because OpenAlex's free day resets at 04:00 UTC, not midnight. Spending in that billing day reached about $0.99, above the project's $0.90 cap (free allowance, no money charged). The downloader now also follows OpenAlex's own remaining balance and stops at $0.90. Only download code changed. No 2020–2024 data fetched.
- **30 Dec, 04:25 UTC:** 96 of 100 topics done, 4 part-done; stopped at the $0.90 cap.
- **31 Dec, 04:18 UTC:** no progress. OpenAlex refused every request, saying this key is one of several free accounts used by one client that share one free daily budget, used up until 06:49 UTC. No other key or route was used to get round this; the run waits for that reset. Saved data is unchanged. The downloader now stops at once on this message instead of retrying. No 2020–2024 data fetched.
- **31 Dec, 07:03 UTC:** all 100 topics complete up to 2019 (shared allowance had reset). Every method's top 10 was locked and pushed (`0054331`) before any 2020–2024 lookup. Outcomes then fetched for all 100 topics (`aee500d`).
- **31 Dec, 07:06 UTC:** the first `test` command crashed while saving, because numpy booleans cannot be written to JSON. No score was shown or saved. Only the saving line was changed; scoring code, seed and data are the same, and the command was run again.

## Result: PASSED (both marks)

Share of each method's top 10 that researchers went on to combine in 2020–2024 (100 topics, 1,000 picks per method):

| Method | Top 10 | Top 10, popular quarter removed |
|---|---:|---:|
| **Learned model** | **20.8%** | **9.6%** |
| Spread | 16.0% | 5.2% |
| Shared neighbours | 15.5% | 4.5% |
| Graph path | 12.2% | 6.3% |
| Popularity | 7.6% | 0.8% |
| Similarity | 6.5% | 6.2% |
| Growing | 5.5% | 2.0% |

Random new pairs: 0.8%.

- **Mark 1:** beats all six. Closest is spread: +4.8 points (95% interval +1.8 to +7.9). Smallest relative gain over the five original rules is +34%, over shared neighbours (20% needed).
- **Mark 2:** beats all six. Closest is graph path: +3.3 points (95% interval +1.5 to +5.2).

**Checked with separate code:** same hit counts; similar intervals from a different random seed; sign-flip p of 0.003 or lower for every comparison; no pick was already linked before 2020; no topic shared with test 1; model file and picks unchanged since they were locked; the loader reads papers up to 2019 only.

**What this shows:** the trained model lists later-combined topic pairs better than these simple rules, for these two fields and these years.

**What it does not show**
- That the ideas are good, new in substance, or useful. A hit means only that two or more papers carry both keywords. Some hits are weak as ideas, such as a topic paired with a country.
- That it is usually right: about 4 in 5 picks were not combined by this measure, and 20 of 100 topics had no hit.
- That test 1 is overturned. Test 1 stays failed on its own, different measure.
- That it works outside economics and transport. **The owner raised this on 31 December: the whole project has looked at two fields only, so neither its failures nor this pass can be assumed to hold elsewhere.** The next fair check is the same frozen method on fields it has never seen.
- Keywords come from today's tagging system, which may carry some later knowledge into earlier papers.
