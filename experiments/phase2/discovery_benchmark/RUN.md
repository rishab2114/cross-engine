# Replay notes

The [pre-score plan](PLAN.md) is commit 520bf884372dae4f1f01687cbae256ac7774d3fe. These are development tests. Do not reuse them as fresh confirmation.

## Inputs

Use Python 3.12, NumPy, scikit-learn, PyTorch CPU, llama-cpp-python 0.3.38 and pytest. The original graph module used was src/discovery/graph.py SHA-256 865129f6ec3b60b14be694f9df45cd4c0f4bde37b4cdf7226b3d13412088fab5 from the local Cross Engine checkout 9a58832324ba5e6a72fbbce21a1402b3810e784e. Use the inherited open_discovery/evolution controls and episodes modules and the earlier generated output/sources.json (c8a39ab01312399d263a46e983e7d1fac430594909dd5aaa1091f147eb57fa1d). Hybrid SVD follows the history factorization in experiments/hybrid/temporal.py at local hybrid checkout 97d9a8ebedaa5fd0c4e7148d358f4e530e08c17c. Only the algorithm is adapted. It uses a symmetric co-occurrence matrix in place of a directed method/problem matrix. No original architecture was trained or modified.

* [Alien code](https://github.com/alejandrohdez00/alien-space-of-science/tree/a55d660de75c99afe9e0948781cdb828fe3798eb). Use [temporal.tar.gz](https://huggingface.co/datasets/alejandrohdez/alien-data) and the [temporal checkpoints](https://huggingface.co/alejandrohdez/alien-models). See PLAN for archive SHA-256. The attached manifest pins the model hashes. The full paper catalogue contains post-cutoff material. Rankings use only the 2024 coherence splits and supplied cutoff scores. The evidence audit reads metadata after scoring.
* [NASA August 1995 web log](https://ita.ee.lbl.gov/traces/NASA_access_log_Aug95.gz) as nasa.gz and [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/binpack1.txt) as binpack1.txt. Byte digests are checked in tasks.py. Retain locally under source terms. No IP addresses, URLs from requests or raw records saved here.
* Local Qwen2.5-0.5B-Instruct GGUF SHA-256 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db. Use the matching file to replicate logits. This small model is a pilot and cannot stand in for a strong current model.

## Procedure

Use an empty output folder with copies of these scripts and models.json. Keep the saved JSON results separate because the scripts use exclusive creation. Set ALIEN and CROSS to the upstream code and Cross Engine root directories, QWEN to the GGUF path and OPEN to experiments/phase2/open_discovery. Place the three input archives/files above in the working folder.

```sh
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$CROSS/src/discovery:$OPEN/evolution:$ALIEN"
tar xzf temporal.tar.gz data/temporal/coherence_2024 data/temporal/targets_2025.json data/temporal/clusters_2024.json data/temporal/candidate_scores.npz
python fetch.py
python align.py
python temporal.py build
python temporal.py score
python alien_audit.py
python median_audit.py > cleanmedian.json
python taxonomy.py > taxonomy.json
python inspect_hits.py
python choose.py "$QWEN" "$OPEN/output/sources.json" decisions.json
python tasks.py
python check.py > checks.json
python -m pytest -q test_bench.py
```

The first concurrent attempt to read decisions.json during generation stopped with an empty-input error before scoring. Run these commands sequentially. Each comparison uses the same cases and program semantics. Execution is memoized by program ID, so identical portfolios or choices yield identical scores. CPU times are for the whole task or model arm on a shared cloud CPU, not comparative inference latency. Testing all seven options for audit does not feed their held-out losses back into selection.
