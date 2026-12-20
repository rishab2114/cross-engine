# Replay notes

Use a fresh output directory. Commands assume the assembly directory as working directory and external artifacts at the paths named below. Raw abstracts, model weights and third-party datasets are excluded. Source hashes are in the receipts. Python 3.12, CPU, NumPy 1.26.4, scikit-learn 1.8.0, torch 2.8.0+cpu, transformers 4.57.6, tokenizers 0.22.2 and llama-cpp-python 0.3.38. No new training of a foundation model.

- [SciREX release](https://github.com/allenai/SciREX/tree/master/scirex_dataset) dev.jsonl. [SciClaim](https://github.com/siftech/SciClaim/tree/main/PubMed) train_pos_pubmed_238.json and test_pubmed_100.json. Respect each data license.
- [Alien](https://github.com/alejandrohdez00/alien-space-of-science) released papers/clusters_80.json under ROOT. [PL-Marker](https://github.com/thunlp/PL-Marker) released SciERC mentions under ROOT/17tuOqpKDGNtWKioDwjGOVsTKwTntq2gR. Use the original SciERC test JSON lines at TEST and prior interface freeze directory at EXT containing pl_marker.json and lock.json. See [prior diagnostic](../interfaces/README.md). Use matching hashes. The archive folder carries summary receipts from the hybrid environment. GLiNER2 was not rerun.
- The packed and [DyGIE++](https://github.com/dwadden/dygiepp) CPU adapters come from the hybrid canonical experiment snapshot 97d9a8ebedaa5fd0c4e7148d358f4e530e08c17c, with unused scoring CLI removed from extractors.py. MIT notices included. The lightweight archive uses weights.th as dy.th, dyvocab.txt and vocabulary/ with SciERC labels. Weight hashes in archive. [PURE approximate SciBERT](https://nlp.cs.princeton.edu/projects/pure/scierc_models/rel_approx-scib-ctx0.zip) independent inference port, no PURE entity model. The first direct download timed out. Ranged retry succeeded. Checkpoint SHA256 eb87b5469dd68de79569e8aa09de7725c7b40a24e0105f7e74a2b0a882911fe1. Existing cloud Qwen GGUF SHA256 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db. Archived prediction files contain offsets only, no raw source text. Model ports lack a full parity audit.
- Failure recovery included restoring missing tokenizers and DyGIE vocabulary, then correcting the archive path for the comparison. No protocol changes to the previous studies.

```sh
export PYTHONPATH="$PWD/../interfaces:$PWD:$PYTHONPATH"
python atoms.py .. ../../../composition_2b/design.json "$TRAIN" audit
python receipt.py audit/atoms.jsonl local_index.json
python qualify.py "$TRAIN" "$CLAIMS" local_qualifiers.json
python roles.py "$TRAIN" "$CLAIMS" local_arguments.json
python assembly.py "$DEV" local_results.json
python compare.py "$TEST" "$ROOT" ../interfaces predictions 3 local_comparison.json
(cd predictions && python ../paired.py "$TEST" "$EXT" ../local_full.json)
python integrate.py "$ROOT" predictions "$TRAIN" 3 pilot.json
python integrate.py "$ROOT" predictions "$TRAIN" 100 full_frames.json "$EXT"
python report.py
python -m pytest -q test_m1.py ../interfaces/test_interfaces.py
```

The reporting script creates local_routes.json and preserves the checked-in receipt. Both the paired scoring and local routing receipt reproduced byte-for-byte in the final replay. For inference in an empty output folder, run the following with absolute paths to the script and artifacts.

```sh
python "$CODE/models.py" dy "$ROOT" "$DY" 100
python "$CODE/models.py" pure "$ROOT" "$PURE" 3
python "$CODE/models.py" packed "$ROOT" unused 3
python "$CODE/models.py" qwen "$ROOT" "$GGUF" 3
```

17 focused tests passed. The two in-domain runs matched byte-for-byte, both integrations reproduced from saved predictions and the scoring replay matched the comparison receipt. Input token offsets in SciERC model files are inclusive. Assembled arguments are half-open. Claim modifiers in integration output are relative to the sentence identified by claim_scope.
