# M1 shared conditions and direction • 21 December 2026, 12:54 SGT

**Decision.** Keep the original claim frames as the default. The experimental layer finds more qualifier phrases and some shared conditions. It does not improve complete claim recovery. All 860 occurrences retain their source offsets. No registered study or research corpus changed.

## What the experiments found

[Deployed alternatives](layer/claims.json) · [First span ablation](ablation/claims.json) · [Full contextual re-encoding](second/claims.json) · [External transfer](layer/cord.json)

The 238 positive SciClaim PubMed training records train the models. The 23 validation records select a phrase score threshold of 1 from 11 values, using exact qualifier F1 and breaking ties toward the higher threshold. Only seven validation qualifiers and no shared reference links were available. The 100 evaluation examples are previously inspected. Further changes after the first evaluation are exploratory. The separate 18 CORD-19 examples come from the existing SciClaim archive. They test another biomedical source. No evidence here establishes generalization to other disciplines.

|Exact PubMed outcome|Original|Experimental bounded scope|Preserve all alternatives|
|---|---:|---:|---:|
|Qualifier spans, correct / predicted / reference|17 / 28 / 48|23 / 41 / 48|23 / 41 / 48|
|Qualifier links to predicates|16 / 23 / 57|20 / 35 / 57|21 / 38 / 57|
|Links for conditions shared by multiple predicates|0 / 4 / 18|2 / 12 / 18|2 / 12 / 18|
|Fully qualified argument–predicate–argument tuples|6 / 18 / 33|5 / 22 / 33|6 / 25 / 33|

Qualifier F1 rose from .447 to .517. The paired record bootstrap interval for the difference was −.009 to +.169 (2,000 draws, seed 73). Bounded link F1 rose from .400 to .435. Fully qualified F1 fell from .235 to .182. Directly replacing all three phrase types with CNN-enhanced predictions also hurt complete recovery. A shared link requires the same condition span on multiple predicates in the prediction and reference independently. A coordinated argument list under one predicate does not automatically imply multiple independent claims. The original triple construction crosses arguments under each predicate and can generate spurious combinations.

In the first ablation, assigning every candidate condition to every non-overlapping predicate between gold spans produced four incorrect links with exact endpoints. The scoped alternative produced one. Broadcasting recovered more shared links (6/18 vs 2/18) at the expense of assigning unrelated conditions. Neither policy establishes scientific validity.

On CORD-19, bounded scope recovered one of nine qualifier links from eight predictions vs one from two originally. Neither recovered any of eight complete tuples. This small split contained no shared qualifier links. It cannot establish the safety of sharing. Exact condition assignment remains a bottleneck.

## Implementation

- [encode.py](encode.py) uses frozen spaCy en_core_web_sm 3.7.1 96-dimensional contextual token vectors, keeping supplied tokenization. [phrases.py](phrases.py) learns span scores from boundaries, surrounding context, pooled interior and width. Candidate intervals up to 24 tokens may overlap or nest. Hard negatives share one boundary with a training qualifier. The original CRF is retained.
- [token_model.py](token_model.py) adds contextual features to independent type-specific CRFs. [deploy.py](deploy.py) reuses only the new qualifier proposals with the prior arguments. Each old sentence frame is recomputed and checked for exact agreement before writing.
- [scope_links.py](scope_links.py) keeps each condition attached to its own predicate. It can extend an existing link across explicit coordination, with checks for competing scopes, contrast and sentence boundaries. This is a heuristic and can miss trailing or implicit qualifications. [check_layer.py](check_layer.py) evaluates the actual outputs. In the bounded view, in_scope indicates a proposed link, not validation. Keep source alternatives separate when their conditions conflict.
- [direction.py](direction.py) distinguishes argument reversal, symmetric association, explicit negation, opposite sign, modality and changed scope. It abstains when parsing or comparison is ambiguous. The rule-based effect category describes wording and does not establish causality. [polarity.py](polarity.py) learns an independent sign estimate. It never determines causal direction.

## Contradiction and transfer checks

[Polarity](polarity_matched.json) · [Initial direction probes](challenge.json) · [Revised direction probes](revised_challenge.json) · [End-to-end probes](cross/scores.json) · [Clause fallback](clause_results/summary.json)

On identical predicted association spans, always-positive polarity gave .514 F1 and 13 opposite signs. The learned model gave .684 and one opposite sign (66/76 predictions correct against 117 reference signs). With reference spans it reached .872. On CORD-19 predicted spans it reached .683, compared with .449 for always positive. Sign evaluation does not establish negation or contradiction accuracy.

Six synthetic fields cover transport, economics, physics, computing, ecology and materials. The direction probes supplied entity, predicate and condition boundaries. The first parser resolved 21/42. A fallback for simple intervening auxiliaries and passive constructions resolved 42/42 on rerunning the same probes. This is a regression test after development on these examples. Exact scope comparison cannot detect equivalent units, synonyms or time intervals. No automatic truth verdict follows.

For the 18 controlled coordination cases the scope rule matched every expected set given the spans and initial links. With tokenized text alone the experimental model recovered just 1/30 correct links. A separate clause parser built after this failure recovered 29/30, but its six PubMed and three CORD-19 candidate links yielded zero exact matches. This parser remains a separate diagnostic. Do not promote its predictions.

## Review artifacts

[Summary](final/summary.json) · [Sentence records](final/records.jsonl) · [UID index](final/index.jsonl)

100 original papers, 607 sentences, 258 existing triples. The overlay adds 156 qualifier spans with 16 overlapping span pairs, 111 alternative links including 12 coordination additions, and flags 23 links outside bounded scope. The 22 original qualified tuples remain accessible. There are 54 in the bounded view and 70 across alternatives. All are unverified proposals. Only 18 of 258 triples had resolvable rule-based relation metadata. The learned sign view had 49 positive, seven negative and 202 unmarked, including one disagreement with a nonzero rule sign.

Index rows are [UID, zero-based sentence row, matching candidate indices]. All character ranges are half-open within the abstract. Look up the version hash in the original records before displaying the source. Retain negation, uncertainty and attribution cues from the original atom sidecars. No independent expert labels were acquired. The final overlay reproduced byte-for-byte, and 45 focused tests passed.

**Next experiment.** Freeze a fresh cross-disciplinary set with independently annotated shared and contrasting conditions. Compare complete argument binding using reference spans versus predicted spans, separating misleading qualifications from missing ones. Retain contradictory readings for adjudication.

[Replay instructions](RUN.md)
