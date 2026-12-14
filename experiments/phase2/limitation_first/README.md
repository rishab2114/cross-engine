# Does the proposed change address the target failure?

**Decision on 14 December 2026.** Defer another static-vector training run for word order. Keep maximum token displacement as a cheap diagnostic. No evidence here warrants scaling up the role-based combination. This assessment is specific to word order. The previous S1 hypothesis about word senses remains untested on independently labeled ambiguous examples.

## Before spending compute

[Proposal inputs](proposals.jsonl) · [First-pass advice](decisions.jsonl) · [Study design](PLAN.md) · [Raw results](results.json)

Provide a sourced target limitation, the exact operation changed, the expected response, a falsifier and the cheapest competing explanation. Then check whether the defect occurs in the evaluation data, whether the candidate can change the relevant signal, and whether it improves on the control. Invariance rules out a particular mechanism. Sensitivity alone does not justify training. A positive paired interval leads only to a small independent replication. Keep every candidate available.

Run `python preflight.py < proposals.jsonl` for advisory JSONL. This is a separate planning step, with no job submission, deletions or changes to registered scripts. A researcher supplies evidence and the mathematical justification. The program checks completeness and numerical consistency but cannot independently prove a submitted assertion. Use a diagnostic relevant to the target, with a paired difference in a bounded metric where higher is better. These binary-task checks cannot be blindly applied to other endpoints.

## Where the preceding architecture fails

[Kenter and de Rijke, §6](https://doi.org/10.1145/2806416.2806475) explicitly identify lost word order and question whether their evaluation exposes it. Our [previous reduced implementation](../transfer_validation/transfer.py) averages static word vectors and then compares sentence means. For any permutation, the two sums are equal. This remains true after list supervision, dictionary training or any other change to the static lookup. Even adding a position vector before averaging yields two independent sums. Token-position interaction is needed for this intervention to work. This observation does not apply to contextual attention. We checked the original function and additive variant on 100 random lookups with maximum discrepancy below 1e-12.

[PAWS](https://aclanthology.org/N19-1131/) provides a targeted challenge. We retained distinct token sequences with exactly the same token counts after the preceding lowercase alphanumeric tokenizer. Label 1 means paraphrase. Tokenization can lose meaningful punctuation. Differences can also arise from dataset construction. This is a diagnostic subset, not a PAWS leaderboard result.

|Development source|Pairs|Reordered same multiset|Positive|Negative|
|---|---:|---:|---:|---:|
|MRPC train|4,076|9|9|0|
|PAWS-Wiki validation|8,000|807|245|562|

MRPC training had no negatives in this slice. AUC is undefined. The prevalence of these exact collisions does not measure all word-order errors.

|PAWS validation slice, no model fitting|Changed from identity|AUC|
|---|---:|---:|
|Mean of static word vectors|0|0.500|
|Mean after positional addition|0|0.500|
|Exact token-position binding|807|0.563|
|Directed adjacent bigrams|776|0.557|
|All directed precedence pairs|805|0.772|

The last three use set Jaccard. Precedence beats adjacent bigrams by 0.215 AUC, paired 95% interval 0.157 to 0.275. This initially suggested replication. The next control changed the decision.

## Follow-up challenges

[Movement controls](sensitivity.json) match each occurrence in order and compute negative normalized displacement. Maximum displacement reaches 0.789 AUC. Precedence minus maximum displacement has interval −0.036 to +0.002. Keeping the first example per unique multiset leaves 426 pairs, 105 positive. Precedence falls to 0.707 and maximum displacement to 0.749. Movement may capture how the examples were constructed. It does not establish semantic understanding.

[Four authored counterexamples](stress.json) break every positional method above. Swapping Sam and Lee in “Sam and Lee met” preserves the relation. Swapping them in “Sam called Lee yesterday” reverses the roles. Identical position patterns lead to identical scores.

[Role follow-up](roles.json) adds subject and object links to the control for tie-breaking. Verb lemma, role and lowercased token form a link. Coordinated arguments share a role. This rough proxy lacks full passive and semantic role handling. It distinguishes the four crafted examples. Both sides had usable links in 568/807 pairs, 174 positive. On these same pairs movement scored 0.7658, roles alone 0.6078, hybrid 0.7668. On one example per multiset with coverage (311 pairs), the difference interval spans zero (−0.00031 to +0.00213). Retain as an exploratory probe. No training or expansion justified from this comparison.

All intervals are paired, label-stratified percentile bootstraps with 1,000 draws, seed 14. They assume independent rows and do not correct for multiple exploratory comparisons. The first-pass advice file uses the original baselines. Movement and role results are post hoc. Before promotion require a fresh, independently labeled, displacement-matched panel of harmless and meaning-changing reorderings, including active/passive alternatives. Compare with the strongest cheap control at equal coverage, not only easy negatives.

## Reproduce

Use [the transfer environment and MRPC training file](../transfer_validation/REPLAY.md), DuckDB 2.0.1 and, for roles only, [the existing spaCy environment](../atom_trials/DIRECTION.md). Use the [published PAWS-Wiki labeled validation parquet](https://huggingface.co/datasets/google-research-datasets/paws/blob/161ece9501cf0a11f3e48bd356eaa82de46d6a09/labeled_final/validation-00000-of-00001.parquet) under its upstream terms. The original Google Storage archive returned 403. Only validation was downloaded from Hugging Face. No benchmark text redistributed. Check input hashes against results.json. Use the same environment for exact replay.

```sh
python study.py /tmp/cetv/train.tsv /tmp/ce_paws.parquet | cmp - results.json
python controls.py /tmp/ce_paws.parquet | cmp - sensitivity.json
python counterexamples.py | cmp - stress.json
python roles.py /tmp/ce_paws.parquet | cmp - roles.json
python preflight.py < proposals.jsonl | cmp - decisions.jsonl
python -m pytest -q test_preflight.py
```
