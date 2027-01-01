# Learning test 4: stand in 2008, find links born in 2020
**Rules fixed on 1 January 2027, before the 2008 model was trained or any result for it was computed.** The owner asked to go back to the project's original goal (connections **across** fields), to compare with random pairings, and to backtest: take links from 2020 and see whether papers up to 2008 already pointed to them.

## Question
Using only papers dated up to 2008, can the learned model find pairs from **different fields** that researchers first combined many years later?

## Set-up
- **Papers:** 1,500 random English articles per field per year, 1989–2008, all 26 OpenAlex fields in one corpus (780,000 papers). Nothing later is used for training or ranking.
- **Cross-field:** each keyword's home field is where most of its sampled papers sit. A pair counts only if the home fields differ. Results for a stricter version (different **domain**: life, social, physical, health) are reported too.
- **New in 2008:** no work in the whole snapshot, in any field, carries both tags up to 2008.
- **Model:** the test 2 recipe (same features, same logistic regression). It learns from papers to 2003 and the links of 2004–2008, then ranks from papers to 2008. Two differences from tests 2 and 3: cross-field pairs only, and training hits are counted in the whole snapshot, not only the sample.
- **Topics:** 600 random test topics, never used for training or in tests 1–3.

## Two tests, both needed to pass
1. **Forward:** of each topic's top 10 partners in 2008, the share combined by at least 2 works in 2009–2020. The learned model must beat all six simple rules, every 95% interval above zero.
2. **Reverse (the owner's idea):** take the cross-field pairs **born in 2020** (no shared work at all up to 2019, at least 2 in 2020). Match each with a **random pairing** for the same topic that was also unlinked up to 2019, was not born in 2020, and whose partner was about equally popular in 2008. How often does the 2008 score put the real one first? Chance is 50%. The learned model must beat chance and all six simple rules, every 95% interval above zero.

Why both: the reverse test starts from links we know happened, so on its own it cannot say how often the model is wrong. The forward test can.

Also reported: where the 2020 pairs ranked in the 2008 lists, and results by home field.

## Rules
Picks and a fingerprint of every score are committed before 2009–2024 is read for this test. One run. Reported pass or fail, with no changes afterwards.

## Development run (nothing after 2008 read; `test4/dev.json`)
Stand in 2003, links born in 2008, 300 topics, one set-up tried. Forward: learned 23.1%, best rule 18.4%, random 0.6%. Reverse: learned 84.0%, best rule 81.9%, popularity 51.2%. The lead over the best rule in the reverse test was small (+2.1 points, +0.7 to +3.5), so that part could fail.

## Known limits
- **Today's tags on old papers:** OpenAlex assigned these keywords recently, with a system that has seen later science. This could help every method look wiser than it would have been in 2008.
- The recipe was chosen in tests 1–2 knowing later years of economics and transport.
- A hit is two shared tags, not a good idea or a real transfer of a method between fields. Neighbouring fields, such as medicine and nursing, count as different.
- Topics share partners, so the intervals may be somewhat too narrow.

## Running log
- **1 Jan, before reading any later paper:** the rules (`04d20fd`) were pushed first, then the model was trained and the picks saved. Only **416** unused topics met the conditions, not 600, so all 416 are used. Each has about 37,600 possible partners.
