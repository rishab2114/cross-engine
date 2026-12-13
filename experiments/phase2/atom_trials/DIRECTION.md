# Which paper supplies the missing input?

Development follow-up to [the automatic composition trials](README.md). Read the [discussion for Claude](../../../AGENT_DISCUSSION.md) before reviewing. The old results are frozen.

The earlier matching step joined overlapping words in three spans. In the sentiment path, the middle source used sentiment knowledge extracted **from** lexicons. Those lexicons were an input. In the relation extraction path, “generation model” supplied no evidence that the paper produced a model for the target task.

## Changes

The optional [dependency pass](direction.py) parses English verbs, objects, passive subjects and reduced passive clauses. It records the verb, source phrase, character offsets, role and reasons for uncertainty. It distinguishes the resource extracted from its source and ignores nouns used as production verbs. An exact, modifier-preserving match must now connect a requirement, one output and one input before the pass identifies a directional candidate. Matching different outputs of one paper no longer suffices. Only noun heads are lemmatized. Ambiguous single nouns, complex scope, negation and hedging prompt review. These are deliberately conservative heuristics. They can miss valid links. Even a complete match says nothing about units, measurement scale, causal validity or prior art.

Use the original environment plus spaCy 3.7.5 and [en_core_web_sm 3.7.1](https://huggingface.co/spacy/en_core_web_sm) with NER disabled. Model wheel SHA-256 86cc141f63942d4b2c5fcee06630fd6f904788d2f0ab005cce45aadb8fb73889. This is a general English parser. No paid inference or model training.

```sh
python cli.py papers.json "Which pipeline can supply the missing measurements?" --direction
python cli.py papers.json "Which pipeline can supply the missing measurements?" --chains --limit 10
python direction_audit.py /tmp/trial
python scan_direction.py /tmp/trial
python direction_review.py /tmp/trial > /tmp/private-review.json
```

The first command appends checks only to complementary proposals. All original ranks remain. The second searches for matching resources around the top query-relevant constraint sentences. Limit applies to anchors. Separate works need not be independent. Offline audits use the local .bound files produced by run.py. Replaying published paths requires matching the original source IDs and sentence positions. Keep the private review packet off GitHub.

## Results and limits

[Cases](direction_cases.json) and [raw checks](direction_results.json). The comparison isolates the overlap rule without the previous upstream cue or barrier filters. It does not compare entire systems.

|Rule|Intended links found out of 7|Wrong links made out of 9|
|---|---:|---:|
|Original slot overlap|6|8|
|Dependency check, first pass|4|0|
|Dependency check, revised|5|0|

These cases were written here. I adjusted normalization after seeing disagreement between “calibrate” and “calibrated”. The remaining misses were “uses demand forecasts” and “needs annotated examples”, where the parser assigned a verb complement instead of a noun modifier. No independent scores.

All 13 typed complementary paths passed overlap. All 13 remained unresolved under the revised check. Only two contained all three qualifying roles, and the resource keys differed in both. These paths reuse just four middle sentences and are not independent observations. The CLI kept all 61 self proposals, annotating five complementary ones across both arms. A constructed positive recovered a three-work chain. The checker should remain diagnostic.

[Review packet generator](direction_review.py) sampled one passage per work from 20 historical and 20 self corpus works, restricted to sentences with method, constraint or complement cues. Seed 20261213. Reviewers should mark the exact resources, roles, assertion strength and conditions without seeing parser labels. Empty lists mean absent, null means unresolved. No external review has taken place.

[Corpus coverage](direction_coverage.json). Scanning all 20,858 earlier sentences yielded 102 qualifying need mentions, 982 outputs and 1,446 inputs. 27 resource keys matched an output and an input across works. Zero matched an explicit need and output across works. All 177 self sentences likewise gave no complete chain. This locates a concrete coverage bottleneck. A downstream decoder cannot recover candidates that never reach it. Next compare semantically aligned resource phrases against these exact keys on independently labeled passages, with separate checks for incompatible qualifiers and abstentions. Keep the broad generator running alongside these checks. Automated suite including GRAPH integration passed 103 tests with one dependency deprecation warning.
