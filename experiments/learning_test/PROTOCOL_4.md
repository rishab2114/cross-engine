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

## Result (1 January 2027): PASSED both tests
416 topics; 5,574 cross-field pairs born in 2020.

| Method | Forward: top 10 combined 2009–2020 | Learned ahead by | Reverse: 2020 link beats random pairing | Learned ahead by |
|---|---:|---:|---:|---:|
| **Learned model** | **54.7%** | | **80.1%** | |
| shared neighbours (best simple rule) | 48.0% | +6.7 (+4.8 to +8.6) | 78.1% | +1.9 (+1.0 to +2.9) |
| spread | 44.3% | +10.4 (+8.5 to +12.3) | 77.7% | +2.4 (+1.3 to +3.5) |
| path | 36.8% | +17.9 (+15.9 to +20.0) | 77.8% | +2.3 (+1.2 to +3.3) |
| similarity | 29.8% | +24.9 (+23.0 to +26.9) | 64.1% | +15.9 (+13.8 to +18.1) |
| popularity | 16.2% | +38.5 (+36.3 to +40.8) | 50.8% | +29.3 (+27.6 to +31.0) |
| growing | 10.6% | +44.1 (+42.0 to +46.3) | 52.1% | +28.0 (+25.5 to +30.4) |
| Random | 2.4% | | 50% | |

Differences are in points, with 95% intervals. For partners in a different **domain**, the forward result is 49.7% against 43.7% for the best rule.

### How to read it
- **The cross-field signal was visible in 2008.** Real 2020 links beat equally popular random pairings 4 times in 5, and more than half of the top 10 picks came true within 12 years.
- **Most of that signal is in the simple graph rule too.** In the reverse test the learned model adds only 1.9 points over it. In the forward test it adds 6.7.
- **It does not pinpoint 2020 links.** The typical 2020 link ranked in the top 13% of about 37,600 partners. Only 5.8% of them were in the top 1%, so a user reading a short list in 2008 would have missed nearly all of them.
- The forward rate is higher than in test 3 mainly because 12 years give a pair more time than 5, and no list ran short. It does not mean the model improved.

### Examples, drawn at random, not chosen
- **Came true:** electrical conductivity + rhodamine B degradation (19 works); microtensile bond strength + heat treatment (9); personality + locomotor activity (4); fisheries management + new distribution record (7).
- **Did not:** crustal structure + cathodoluminescence; IgM + fecal egg detection; MDMA + occupational exposure.
- **Born in 2020, top 1% in 2008:** motor control + thoroughbred horses; parasitic infection + chlorine disinfection; Medicare + insulin resistance.

Many are ordinary neighbours or generic terms rather than striking ideas. Among top-10 hits, the median is 4 works, and 23% rest on exactly 2.

### Checks
`recheck4.py` recounts everything with separate code: no pick was linked by 2008, and the forward scores are the same. With five new random pairings per 2020 link, the reverse result is 81.2% against 78.9% for the best rule (+2.3, +1.7 to +3.0). Sign-flip p is about 0.0001 throughout.

### Main open threat
The tags were assigned recently, by a system that knows later science. If it gave 2008 papers tags that hint at later links, every score here is too high. This test cannot rule that out. A rerun using only words from the original titles would.
