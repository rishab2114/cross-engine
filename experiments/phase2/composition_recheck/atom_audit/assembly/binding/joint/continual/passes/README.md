# Two more checked learning rounds • 21 December 2026

Starting from b837427, the active80 baseline reproduced every previous evaluation metric. The earlier rejected active112 checkpoint left 112 checked records available for replay. Each new candidate used all accumulated labels plus 32 previously unselected examples ranked by uncertainty of the retained model. These labels already exist in the training pool. The separate all238 comparison previously saw them. No predicted or test answers supplied feedback.

[Decisions](decisions.json) were saved before scoring any test examples. Round one retained active80 because validation condition F1 fell from .571 to .462. Round two accepted active176 because condition, triple and qualified F1 rose from .571/.313/.250 to .667/.474/.364 versus active80. Only seven validation qualifiers were available.

|Candidate|PubMed correct/proposed (33 references)|CORD correct/proposed (99 references)|Raw CORD subset (23 references)|
|---|---|---|---|
|Start 80|0/6|1/1|1/1|
|First 144|0/12|1/3|1/2|
|Second 176|2/14|0/3|0/1|

On PubMed the second model removed four previous incorrect tuples, added ten new incorrect ones and gained two correct tuples. Exact conditions rose from 10/48 to 14/48. The two successes fall below the earlier full-data six. On CORD it lost the only correct tuple, including in the overlapping raw subset. Validation on one source failed to protect transfer. These are reused development records, with no evidence of general autonomous correction. Keep the production default and all older checkpoints. Next use separate multi-source validation and reserve fresh documents for confirmation.

From the continual folder use the existing README environment and a regenerated baseline directory including its models. Run `python two_pass.py repeat fresh_passes` and `python -m pytest -q test_two_pass.py test_checked.py ../test_joint.py`. Seven tests passed. [Scores](scores.json) report correct, proposed, reference and F1, with per-record tuple differences, candidate offsets and the retained view. The scorer uses identical prepared inputs for all checkpoints and reloads retained models separately. An initialization was made explicit for lint after launching the run. The first iteration already assigned those variables before use.
