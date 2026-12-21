# Learning from checked feedback • 21 December 2026

[Plan](PLAN.md) · [Acquisitions and validation](repeat/frozen.json) · [Metrics](repeat/results.json) · [Rollback drill](repeat/rollback.json)

Keep the production extractor unchanged. The learning experiment identified a failure of generalization. Validation scores alone would have selected an extractor that missed all complete PubMed claims.

## Exact qualified claims

Each cell gives correct / proposed. There are 33 reference tuples in 100 raw PubMed sentences, 99 in 117 tokenized CORD sentences, and 23 in the subset of 40 CORD sentences with raw text. The two CORD columns overlap. See the parent experiment for the limits of the tuple proxy. No normalized exact sentence overlaps with training or validation were removed. Related articles and pretraining exposure remain possible.

|Run|PubMed|CORD|CORD raw|
|---|---:|---:|---:|
|Previous default|4/16|0/4|0/2|
|Retained active checkpoint, 80|0/6|1/1|1/1|
|Active 112|1/9|1/3|1/3|
|Random 112|1/16|0/6|0/0|
|Same active labels without masking|3/17|1/2|1/2|
|Active plus 16 simulator statements|0/11|1/8|1/5|
|All 238 plus masking|6/14|0/3|0/2|
|All 238 without masking|4/13|0/3|0/0|
|All 238 plus masking, earlier role model|6/17|1/3|1/2|

The full model improved raw PubMed qualified F1 from .163 to .255. The paired sentence bootstrap interval for the difference was −.069 to +.286 (2,000 draws, seed 73). One selection order, reused development data and few positives limit inference. With the full model's phrases the previous binder also recovered six. On fixed bounded proposals the new binder recovered 3/20, equal to the old count. The masked full model found 20/48 conditions and 16/57 links on raw PubMed versus 15 and 13 originally. On tokenized CORD it found 11/74 conditions and 6/81 links. This rules out a broad claim of improved extraction from these runs. The plain238 and previous-role comparisons and intervals were added after seeing initial results. All common arm metrics and the rollback receipt reproduced.

## What was learned

* Mask each center token, predict its frequent word class from four neighbors using logistic regression, then use the three highest ranking classes as token features. Fit on unlabelled text of the 238 training records only. These are in-sample predictions. Rare words share a class. The limited-label arms can see unlabelled pool text. Previous and fixed-span models use full training supervision and are unsuitable as matched budget controls.
* A CRF per phrase type and logistic classifiers for ordered argument roles and modifiers use syntax, position and context. Mutually exclusive role choices per pair can miss ambiguous mappings. Shared scope uses the earlier bounded rule. Predictions remain proposals.
* The acquisition policy uses average token marginal uncertainty summed over types. It simulates looking up checked dataset labels by row ID. Files are pinned by hash. This is offline replay, with no self-generated labels or live expert. Each update refits on the entire selected history. A smaller validation F1 on any protected metric blocks checkpoint replacement. From 80 to 112 examples validation condition F1 fell from .571 to .462 despite improved tuples. Only seven validation conditions are available. The application of this policy is confined to the active sequence.
* In the rollback drill a damaged copy suppressed argument edges. Reloading active80 restored the exact prediction digest. This verifies recovery from the injected fault. Bad annotations and distribution shifts can still evade these checks.
* Optical irradiance, attenuation, ideal springs and constant-force acceleration each use three observations to fit a scale and select one of four supplied laws. All passed four additional noiseless settings per device. The simulator and learner use the same candidate family. Intervention roles are supplied by templates. This tests a limited self-driving lab idea inspired by [Liu et al.](https://consensus.app/papers/details/w:7833c437-e48b-4ddf-a6b2-508c9132a8a9/). It does not reproduce the hardware or establish new physics. On 16 template paraphrases recovery rose from 0 to 14 after augmentation. Raw PubMed went from one to zero. The [read-only example](example.json) also incorrectly groups an entire clause into one entity.

## Replay

Use the parent joint and scope environments. Include .., ../.., ../../scope, ../../../ and the prior dependency directories on PYTHONPATH. Use the original SciClaim archive at ../../../claim.tgz and the earlier models and data. Set OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1. From this directory run

```sh
python learn_checked.py newrun
python replay.py newrun
python inspect_claims.py newrun 'Pressure reduced flow at constant temperature.'
python -m pytest -q test_checked.py ../test_joint.py
```

Six tests passed. Output directories must be new. Model files regenerate locally. The read-only CLI rebuilds masked features from pinned training text. Receipts use [PubMed](repeat/pubmed.json), [CORD](repeat/cord.json) and [CORD raw](repeat/cord_raw.json) row indices and half-open character offsets, relative to space-joined words in the token arm. Empty proposals are omitted. Metrics are [correct, proposed, reference, F1]. No benchmark text or checkpoints redistributed.

Next isolate errors in coordinated arguments and condition boundaries using independent, document-disjoint annotations. Require measured transfer before enabling updates elsewhere.
