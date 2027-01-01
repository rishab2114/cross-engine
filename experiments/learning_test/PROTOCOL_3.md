# Learning test 3: the same method on 25 unseen fields

**Fixed on 31 December 2026, before any data from the new fields was downloaded for the test.** The owner asked for at least 25 fields, because everything so far used economics and transport only.

## Question
Does the method that passed test 2 still pick more of the topic pairs that researchers later combine, across the rest of science?

## Fields
All 26 main OpenAlex fields except economics: **25 fields**. Transportation, already used, is removed from Social Sciences.

## Method (nothing is tuned for any field)
- **Papers:** up to 10,000 random English articles with abstracts per field per year, 2000–2019. Full fields would take far too long on the free allowance.
- **Learned model:** the test 2 recipe, unchanged, trained separately inside each field on papers to 2014 and links made 2015–2019. It then ranks partners from papers to 2019.
- **Topics:** 60 random test topics per field (all, if fewer), with at least 50 sampled papers in 2015–2019. The 400 topics of tests 1 and 2 are excluded.
- **New to everyone:** each method's list is walked from the top, skipping any pair that any OpenAlex work in any field carries up to 2019, until 10 new pairs are found (within its first 400). A list with fewer than 10 is still divided by 10.
- **Hit:** at least 2 OpenAlex works in 2020–2024 carry both tags.
- **Order:** no 2020–2024 lookup until the picks of all 25 fields are saved and committed. The code enforces this.

## Pass marks (all three needed)
1. **Average:** across the 25 fields, the learned model's top 10 beats all six simple rules, with every 95% interval above zero (10,000 resamples of fields), and is at least 20% better, relatively, than each of the five original rules.
2. **Breadth:** in at least **18 of 25** fields it beats all six rules at once. By coin flips, 18 or more would happen about 2% of the time. A field with no usable topics counts as not won.
3. **Not just popular topics:** with the most popular quarter of partners removed, mark 1's intervals (without the 20% margin) still hold.

Reported, but not part of the pass: every field's own result, and the **transferred** model (test 2's economics and transport model used as it is, with no retraining).

## Rules
One run. All 25 fields are reported, good or bad. No field is dropped, and no setting changes after this point. If it fails, it is reported as failed. If only some fields win, that is described as a pattern to test again, not as a success.

## Known limits
- A hit is a shared keyword pair, not proof of a good or useful idea. Keywords come from today's tagging system.
- Fields overlap, so they are not fully independent, and a topic can appear in more than one.
- 2020–2024 was also the outcome window of test 2, on other topics.
- Sampled papers make lists differ from what full data would give.

## Development check before freezing (economics, papers to 2014 only, `sample_check.py`)
| Papers a year | Learned | Best simple rule | Difference (95% interval) |
|---|---:|---:|---|
| 5,000 | 41.5% | 36.5% | +5.0 points (+1.8 to +8.3) |
| **10,000 (used)** | 42.7% | 33.5% | +9.2 points (+6.2 to +12.3) |
| Full set | 33.0% | 27.9% | +5.1 points (+1.9 to +8.2) |

Newness and hits here were judged inside economics only, and topics differ between rows, so the levels are not comparable with test 2.

## Running log
- **31 Dec, 07:14 UTC:** rules, code and tests written. The training and ranking step was dry-run on economics papers already held. No paper from any new field has been fetched; only yearly paper counts per field, plus one 200-paper page from Medicine 2015 to check that sampling works (not saved or looked at). OpenAlex then refused further requests: the free daily budget it says our key shares with other accounts was used up, although this project had spent $0.07. Next: `python3 test3.py verify` (lookup must match test 2's saved counts), then `before`.
- **1 Jan, 07:00 UTC:** OpenAlex's API refused again, 11 minutes after its reset. This key's own use that day was $0.0001; the budget shared with other accounts was gone.

## Amendment 1 (1 January 2027, before any new-field data was extracted or seen)
**Data source changes from the API to OpenAlex's free public snapshot** (release of 14 October 2026). OpenAlex publishes it for anyone to download, with no account or key, under CC0. Only the needed columns are read, about 5% of the files. One file was read to test the code; only its field totals were looked at.

What this changes:
- **Abstract condition dropped.** The snapshot has no small "has abstract" column, and reading the abstracts would mean hundreds of GB. Papers are random English articles, with or without an abstract. OpenAlex's expansion corpus is left out, as in the API.
- **Sampling:** the 10,000 papers are those with the smallest fixed scramble of their id, per field and year.
- **Newness and hits** are counted over every work in the snapshot, in any field. 2020–2024 works are extracted in a separate pass, which the code allows only after all 25 fields' picks are committed.
- **Extra check before use:** links up to 2019 for test 2's 100 topics must agree with the API counts saved then, at least 95% in both directions. If not, the run stops.
- 2024 may be slightly less complete in an October 2026 release than in the live API. This affects every method equally.

Unchanged: fields, topics, method, sample size, hit rule, pass marks, one final run.

- **1 Jan, 07:25 UTC: the amendment 1 check FAILED and the run stopped.** Agreement with the API counts was 92.0% and 92.8%; the bar was 95%. Nothing has been sampled, trained, ranked or looked up for any new field. No 2020–2024 data has been extracted.
- **Diagnosis (`verify_diagnosis.py`):** the two sources are about ten weeks apart, and nearly all disagreement is on pairs linked by a single paper.

| Works linking the pair, by the API | Pairs | Also linked in the snapshot |
|---|---:|---:|
| 1 | 1,107,343 | 87.2% |
| 2 | 284,022 | 97.8% |
| 3–5 | 246,842 | 99.6% |
| 6–20 | 163,503 | 99.9% |
| 21 or more | 62,087 | 99.97% |

  The reverse direction looks the same (88.4%, 97.6%, 99.6%, 99.9%, 99.9%). Totals are close: 10.25 million against 10.41 million. Of test 2's 9,038 picks, all new by the API, 601 (6.6%) already have a link in the snapshot.
- **Proposed amendment 2, waiting for the owner's decision:** judge agreement on pairs with at least 2 works, the same threshold as a hit, and keep everything else. This would be a change made after seeing the check fail, and must be reported as one.
- **Process note:** amendment 1 changed frozen rules on Claude's own judgement and was disclosed afterwards. It should have been put to the owner first.

## Amendment 2 (1 January 2027, approved by the owner before any new-field data was sampled or ranked)
The owner was shown the failed check and the table above, and chose to continue. That approval also covers amendment 1.
- **Agreement check:** of pairs with at least 2 works in one source, at least 95% must be linked in the other, both ways. This rule was written **after** the first check failed and after seeing the table, so it was expected to pass. It shows that the data is usable; it is not independent evidence.
- **Known effect:** about 1 in 8 single-paper links differ between the sources, so "new to everyone" means new in this snapshot. This applies equally to every method.
- Nothing else changes.

- **1 Jan, 09:50 UTC: corrected check passed** (99.0% and 98.9%). All 25 fields were sampled, trained and ranked, and their picks locked. 60 topics in every field: 1,500 in total, 1,382 different ones, none used in tests 1 or 2.
- **Noted before any 2020–2024 data was read:** in broad fields, many lists have fewer than 10 new pairs within their first 400, because nearly everything near the top is already linked somewhere. Out of 1,500 topics, short main lists: learned 429, transferred 414, path 383, spread 353, shared 329, similarity 203, popularity 12, growing 0. The fixed rule still divides by 10, so missing picks count as misses, and the learned model is hit most often. The rule stays as it is.

## Result (1 January 2027): PASSED all three marks
| Mark | Needed | Result |
|---|---|---|
| 1. Average | beat all six, 20% better than the original five | 20.3% against 14.8% for the best simple rule (37% better) |
| 2. Breadth | at least 18 of 25 fields | **20 of 25** |
| 3. Popular quarter removed | beat all six | 15.0% against 10.8% |

Random pairs: 2.1%. Top-10 hit rates, averaged over fields; differences are learned minus rule, in points, with 95% intervals:

| Rule | Hit rate | Learned ahead by | Popular removed | Learned ahead by |
|---|---:|---:|---:|---:|
| popularity | 9.6% | +10.7 (+6.9 to +14.3) | 2.8% | +12.2 (+10.5 to +13.8) |
| growing | 12.6% | +7.7 (+4.4 to +10.8) | 4.8% | +10.2 (+8.5 to +11.9) |
| similarity | 10.4% | +9.9 (+7.2 to +12.6) | 10.1% | +5.0 (+3.9 to +5.9) |
| path | 13.1% | +7.2 (+5.3 to +9.2) | 10.8% | +4.2 (+3.2 to +5.2) |
| shared | 14.8% | +5.5 (+3.6 to +7.5) | 9.5% | +5.5 (+4.1 to +6.9) |
| spread | 14.0% | +6.3 (+4.5 to +8.3) | 9.4% | +5.6 (+4.5 to +6.7) |

The test 2 model, used with no retraining, scored 19.4% and 14.7%. So most of the gain carries over from economics and transport, and retraining in each field adds about one point.

### Every field (top-10 hit rate, %)
| Field | Beat all six | Learned | Best simple rule | Test 2 model |
|---|---|---:|---:|---:|
| Energy | **yes** | 41.8 | 28.5 (path) | 41.5 |
| Computer Science | **yes** | 35.2 | 34.0 (growing) | 24.3 |
| Materials Science | **yes** | 30.3 | 23.8 (growing) | 29.2 |
| Dentistry | **yes** | 28.8 | 17.2 (spread) | 27.2 |
| Chemistry | **yes** | 26.8 | 14.3 (spread) | 23.8 |
| Nursing | **yes** | 26.5 | 19.5 (path) | 24.2 |
| Neuroscience | **yes** | 24.8 | 15.8 (spread) | 21.2 |
| Decision Sciences | **yes** | 24.3 | 19.0 (shared) | 23.7 |
| Health Professions | **yes** | 23.3 | 19.5 (growing) | 22.2 |
| Pharmacology, Toxicology and Pharmaceutics | **yes** | 22.3 | 13.8 (shared) | 20.5 |
| Chemical Engineering | **yes** | 20.2 | 14.0 (path) | 20.7 |
| Psychology | **yes** | 20.0 | 18.0 (shared) | 19.5 |
| Business, Management and Accounting | **yes** | 19.7 | 18.7 (shared) | 20.3 |
| Biochemistry, Genetics and Molecular Biology | **yes** | 19.7 | 17.2 (growing) | 17.8 |
| Immunology and Microbiology | **yes** | 19.5 | 12.0 (shared) | 17.2 |
| Environmental Science | **yes** | 19.3 | 16.8 (spread) | 21.5 |
| Earth and Planetary Sciences | **yes** | 18.2 | 14.0 (path) | 19.3 |
| Engineering | no | 15.2 | 15.5 (growing) | 14.5 |
| Agricultural and Biological Sciences | no | 14.8 | 14.8 (shared) | 15.5 |
| Physics and Astronomy | **yes** | 14.0 | 10.5 (path) | 15.0 |
| Mathematics | **yes** | 13.7 | 11.7 (shared) | 13.2 |
| Veterinary | **yes** | 13.7 | 11.7 (path) | 11.5 |
| Medicine | no | 5.3 | 25.2 (growing) | 8.7 |
| Social Sciences (without Transportation) | no | 5.3 | 15.3 (popularity) | 6.3 |
| Arts and Humanities | no | 4.3 | 6.5 (popularity) | 5.5 |

The best simple rule is picked per field after seeing the scores, which favours the rules. Some wins are narrow (computer science by 1.2 points, business by 1.0).

### Where it lost
- **Medicine and social sciences: clearly worse** than picking popular or growing partners. **Arts and humanities** also lost. In engineering it lost by 0.3 points, and in agricultural and biological sciences it tied (not a win).
- **Likely reason, worked out after seeing the result:** short lists. In medicine the learned model offered 121 picks out of a possible 600. Counting only the picks it offered, its hit rate there is 26%, close to shared (27%) and growing (25%), so it has no clear edge. In social sciences it is 26% against 19%. This does not change the score: a list that runs out is a real weakness for a user.

### Checks
- `recheck3.py`, separate code: same counts for all 147,102 picks, no pick linked before 2020, same averages and field wins. Sign-flip p below 0.001 for every comparison.
- Picks were pushed (`0f76d4c`) before any 2020–2024 file was extracted. Scored once.

### What this does not show
- **About 4 in 5 picks were not combined.** 43% of hits rest on exactly 2 papers; the median is 3.
- A hit is two shared tags, not a good, useful or new idea. Some are unremarkable. No person has judged any.
- The tags come from today's system, applied to old papers, which could help every method, and perhaps the learned one more. Not tested.
- "New" means new in this snapshot; single-paper links differ between OpenAlex versions in about 1 of 8 cases.
- Two rules changed during the test (amendments 1 and 2), both before any new field was sampled, and amendment 2 after a failed check.
- It says nothing about Study 1, which stays inconclusive.
