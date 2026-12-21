# Joint scientific extraction and source pointers • 21 December 2026

Keep the current default. Experimental predictions have no authority to supply training labels. [Interventions](interventions.json) • [Independent scorer](verify.py) • [Audit](verification.json) • [Raw offsets](raw.json).

## Raw PubMed development results

100 previously inspected SciClaim records with original sentence text. Each cell counts correct / proposed / reference. Exact typed half-open character spans and ordered arguments required. A qualified claim here means arg0, predicate, arg1 and one attached qualifier. Multiple arguments under a predicate create a Cartesian product in the annotations. This proxy omits full scientific meaning, polarity, uncertainty and document context.

|Method|Condition|Link|Qualified claim|
|---|---|---|---|
|Existing|15/28/48|13/22/57|4/16/33|
|Bounded scope|21/39/48|18/31/57|3/20/33|
|Joint, seed 81|2/90/48|3/116/57|0/186/33|
|Pointer on bounded proposals, seeds 81–83|inherited|inherited candidates|4, 3, 4 correct from 29 each|

The pointer receives scope spans only. All three joint runs and their own pointer outputs recovered zero complete raw claims. Agreement with scope gave only 2 correct from 13, 10 and 13. The independent code checks raw bounds, argument order and individual reference edges directly. One reversed candidate per seed matched annotations. The two extractors share data and features. No external reviewer or new labels. Do not promote agreement to truth.

18 tokenizations changed. Every reference boundary remained representable. Bounded scope with supplied tokens recovered 23 conditions, 20 links and 5 tuples. Raw input recovered only 2/18 shared links. Tokenization changes can change contextual features. CORD has 18 supplied-token examples, only six with raw text and just one raw reference tuple. No complete CORD tuple recovered by the new end-to-end arms.

## Where the losses happen

Of 33 tuples, 26 lacked at least one exact required span in bounded scope. 23 lacked one or both arguments, 17 lacked a condition and 12 lacked a predicate. These overlap. Of 17 condition misses, 15 had no overlapping condition candidate. Only seven tuples had all spans available and three were assembled correctly.

Replacing a whole type with references on raw token boundaries removes false positives as well as adding misses. Correct tuples rose from three to eight with reference factors, five with reference conditions and three with reference predicates. Replacing all three gave 10/22/33. Among the remaining 23 misses, 22 involved argument links and one involved only a modifier. Perfect spans do not solve role assignment. These are diagnostic interventions, never deployment results.

## Implementation and replay

Use the [scope setup](../scope/RUN.md) including the previous CRFs, contextual models, cached vectors, spaCy en_core_web_sm 3.7.1 and PyTorch 2.8 CPU. From this folder add ../scope, .. and ../.. to PYTHONPATH along with the earlier dependencies. Use a fresh output directory layout with archived receipts moved aside. Set OPENBLAS_NUM_THREADS and OMP_NUM_THREADS to 1.

```sh
python train.py 81 82 83
python evaluate_joint.py 81 82 83
python diagnose.py
python verify.py 81 82 83
python -m pytest -q test_joint.py
```

238 positive training records, 23 validation records. Shared network over frozen contextual vectors learns BIO tags, relation logits and conditional GRU pointers by joint loss. Training uses annotated candidates and teacher forcing. Inference greedily emits at most one predicate and ordered argument pair per condition when candidates exist. It can overcommit and cannot model all shared scopes. Same-type nested spans exceed BIO capacity. The pointer generates source indices only. Edge-only assembly is evaluated separately.

Initial single-token projection selected by pooled exact condition and qualified counts scored zero validation matches across 16 epochs and seeds 73–75. Only seed 73 evaluated. To reproduce substitute initial/joint.py and initial/train.py in a separate copy. The exploratory revision adds neighboring vectors and pools all three span types with edge and pointer tuple counts for validation across 12 epochs. Early epochs can dominate. See train.log and revised.log (seed, zero-based epoch, matches, predicted plus reference). Results arrays give matched, predicted, reference and F1. Oracle arms supply annotated spans. Audit rows contain offsets only, token runs relative to space-joined tokens. Scripts require existing caches for matched comparisons. Raw model computation uses spaCy on the text alone. Three regression tests passed including reversal and range checks. Repeated raw scope receipts matched byte for byte.

Next test independent corrections of factor boundaries and ordered roles, track regression on a separate untouched sample and log failures. No self-label updates. No changes to frozen studies.
