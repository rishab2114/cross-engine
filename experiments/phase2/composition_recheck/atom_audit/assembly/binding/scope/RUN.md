# Cloud replay

Use a new empty working directory. CODE points to this scope directory. B points to the [previous binding run](../README.md) with audit/models, domain/frames.json, domain/sentences.json, val.json and the previous training files one level up. BASE points at atom_audit with build/propositions.json and the unchanged design at ../../composition_2b/design.json. Use the previous dependency versions. Copy CORD-19/val_pos_cord_18.json from the [SciClaim release](https://github.com/siftech/SciClaim) to cord.json. Keep input basenames and versions intact. Intermediate arrays, pretrained weights and abstracts are excluded from Git.

```sh
export PYTHONPATH="$CODE:$CODE/..:$CODE/../verification:$CODE/../..:$CODE/../../../interfaces:$PYTHONPATH"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
TRAIN="$B/../train.json"
TEST="$B/../claims.json"
MODELS="$B/audit/models"
python "$CODE/encode.py" vectors "$TRAIN" "$B/val.json" "$TEST" cord.json "$B/domain/sentences.json"
python "$CODE/phrases.py" vectors "$TRAIN" "$B/val.json" "$MODELS" calibration.json
python "$CODE/token_model.py" "$TRAIN" vectors contextual
python "$CODE/bench.py" vectors "$TRAIN" "$MODELS" calibration.json ablation "$B/val.json" "$TEST" cord.json
python "$CODE/revised.py" vectors "$TRAIN" "$MODELS" contextual calibration.json second "$B/val.json" "$TEST" cord.json
python "$CODE/check_layer.py" vectors "$TRAIN" "$MODELS" contextual calibration.json layer "$B/val.json" "$TEST" cord.json
python "$CODE/polarity.py" vectors "$TRAIN" "$MODELS" polarity_matched.json "$TEST" cord.json
python "$CODE/challenge.py" revised_challenge.json
python "$CODE/crossfield.py" vectors "$TRAIN" "$MODELS" contextual calibration.json cross
python "$CODE/clauses.py" clause_results cross cross/input.json "$B/domain/sentences.json" "$TEST" cord.json
python "$CODE/deploy.py" "$BASE" "$B" vectors contextual calibration.json final
diff -qr "$CODE/final" final
python -m pytest -q "$CODE/test_scope.py" "$CODE/test_clauses.py" "$CODE/../verification/test_verification.py" "$CODE/../test_binding.py" "$CODE/../../test_m1.py" "$CODE/../../../interfaces/test_interfaces.py"
```

The pre-fix challenge.json is a historical receipt. Current code should reproduce revised_challenge.json. The CNN features come from the spaCy pipeline, with no fine-tuning of that encoder. All score intervals are descriptive, ignoring training variation and multiple comparisons.
