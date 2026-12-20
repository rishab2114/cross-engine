# Interface recovery evaluation • 20 December 2026

Fixed development pool. Keep all 860 original occurrences across 100 papers. Recheck the 743 previously without a role separately. Report explicit input, output, directed influence and non-directional association separately from context, abstention and malformed references. Never infer a causal relationship from association or promote an intention to a result. The new sidecar must preserve alternatives, parent offsets, uncertainty and unresolved references. No candidate deletion.

## External human-annotated diagnostic

Use only the existing SciERC data. Fit a sparse logistic classifier on the 350-document training split to detect within-sentence directed USED-FOR pairs from span text and context without gold entity types as features. No threshold tuning on test. Use default 0.5 decision threshold. Score exact four-token-boundary matches including direction against the previously inspected 100-document split. Compare with a directional cue baseline using the same candidate spans. Separate end-to-end noun-chunk candidates, released PL-Marker candidates and an oracle entity-boundary condition. Report micro precision, recall, F1, reachable edge count and paired document bootstrap differences, 2,000 replicates, seed 73. Verify alignment and commit prediction fingerprints before scoring. This is a test on independent annotations of one relation family, not a blind confirmation or accuracy on economics or transport.

## In-domain review

Generate a prediction-blind review task for all original occurrences with exact source locations. The unit is the highlighted predicate in context. Ask independent reviewers to mark actual endpoint spans, source direction, negation, uncertainty and attribution. Allow context and unresolved labels. Require two different reviewer IDs and separate, explicit adjudications for disagreements. Measure exact roles and offsets, false positive rates on context, and number of complete supported relations, including all abstentions in recall. Do not manufacture reviewer judgments. Development spot checks are not independent labels.
