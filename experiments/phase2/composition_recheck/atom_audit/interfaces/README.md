# Scientific interface quality • 20 December 2026, 21:12 SGT

Development analysis on the same 100 papers. See [evaluation plan](PLAN.md), [counts](run2/counts.json), [occurrence predictions](run2/predictions.json) keyed to the original UID, and [external scores](ext/external.json). No corpus growth, ranking gate or edits to original atoms.

## What changed

Source-checked rules restore some nominal qualifiers, detect explicit pairs and dependency direction, and abstain on generic operands, missing passive agents and some objectives. Inspect the original record by UID for parent, modality, condition cues and alternative readings. Flags require review. Even a negated or uncertain relationship can have identifiable endpoints. Association never establishes causality.

Of 743 previously unknown predicates, 22 now have association candidates, 8 directional influence candidates, 3 inputs and 1 output. 709 remain unknown, including 543 outside the rule inventory, 82 reporting clauses and 51 research aims. Some predicates have no scientific interface. For example, a reporting verb may introduce a separate predicate that carries the actual claim.

Of 117 previous hints, 51 keep their type, 3 become associations and 63 lose the hint under these rules. Overall 88/860 receive a candidate and 772 abstain. This is lower coverage. The first development pass flagged 31 previously unknown records. Inspection exposed comparison subjects and generic amounts. Revised rules and nominal expansion produced 34. Remaining risks include truncated phrases, a predictor mistaken for a symmetric association, scope of negation, and attribution of an embedded claim to a reporting verb. No independent in-domain precision or recall yet. Never count the 34 as verified gains.

## External diagnostic

Separate sparse directional USED-FOR experiment on previously inspected SciERC. Predictions locked at 60472d88 before scoring. Human annotations here do not validate the economics and transport rules. Counts below are exact directed pairs on 100 documents and 533 reference relationships.

|Candidate source|Reachable|Correct / proposed|Precision|Recall|F1|Cue F1|95% paired interval for F1 difference|
|---|---:|---:|---:|---:|---:|---:|---:|
|Noun chunks|244|81 / 613|.132|.152|.141|.107|.012 to .059|
|Released PL-Marker spans|395|135 / 290|.466|.253|.328|.305|−.012 to .060|
|Reference spans|533|181 / 272|.665|.340|.450|.420|−.011 to .075|

PL-Marker candidates missed 138 reference links at the span stage. The classifier missed another 260 reachable links. Investigate relation assignment alongside span quality. No demonstrated advantage over the cue rule with PL-Marker spans. This experiment uses released entity predictions and a separate relation model. Retain the published relation head as a comparator. External JSON counts are correct, predicted, gold. Metrics are precision, recall, F1. reverse_only counts incorrect guesses whose reversal is gold, even if both directions were proposed.

## Reproduction

From this directory with existing artifacts, use new output directories. The external run used NumPy 1.26.4, scikit-learn 1.8.0 and spaCy 3.7.5 with en_core_web_sm. Input hashes are in ext/lock.json. Both the interface outputs and external predictions and scores reproduced byte for byte. Eight focused tests passed.

```sh
python interfaces.py ../build/propositions.json ../../../composition_2b/design.json audit
cmp audit/predictions.json run2/predictions.json
python relation.py freeze "$SCIERC_TRAIN" "$SCIERC_TEST" "$PL_MARKER_TEST" replay
cmp replay/lock.json ext/lock.json
python relation.py score "$SCIERC_TEST" replay
cmp replay/external.json ext/external.json
python -m pytest -q test_interfaces.py
```

## Independent annotation protocol

Give two independent readers only audit/review.json and these instructions. Keep outputs private. Wrap the filled list as {"reviewer":"unique ID","items":[...]}. Preserve each source and focus. Mark the focused predicate in context. Record zero-based half-open character spans in the abstract for the smallest complete noun phrases including defining modifiers.

- input identifies one resource or method used. output identifies one measured or produced quantity.
- influence requires two spans in source then affected order. association takes two unordered endpoints.
- context means no interface at this predicate. unknown means unresolved. Both take an empty list.
- Mark negated and uncertain as booleans for the focused assertion. Use attribution authors, other or unclear. Document ambiguous scope in notes.

```sh
python review.py audit first.json second.json result.json
# If result.json contains conflicts, have a distinct third reader complete that packet.
python review.py audit first.json second.json final.json adjudicated.json
```

The scorer requires full coverage, different IDs and explicit adjudication of every disagreement including qualifiers. IDs alone cannot establish independence. Exact kind and spans determine interface scores. Qualifier accuracy and factual truth remain unmeasured. A predicted interface on unknown counts against precision. Abstentions on reference interfaces reduce recall. Context false positives are separate. Complete pairs measure endpoint recovery only.
