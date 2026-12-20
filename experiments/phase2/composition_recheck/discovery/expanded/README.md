# Expanded abalone comparison • 20 December 2026 UTC

[Plan](PLAN.md) · [Forecast commitments](locked/lock.json) · [Nine-arm scores](locked/results.json) · [All 320 paired errors](locked/paired.json) · [Original comparison](../README.md)

## What changed

The earlier 6 wins, 23 ties and 3 losses were over 32 calibration sets of eight observations each. The expansion uses **320 disjoint calibration sets** at that budget. Each set yields one paired comparison of the learned diamond exponent pattern and the stronger degree-three control on a common pool of 950 rows from 761 distinct predictor groups. The count of calibration sets increased tenfold. The number of evaluation rows decreased from 3,855 because more groups went to calibration. This reuses previously examined UCI data, including rows that changed roles. The result is a stability analysis, not a fresh replication.

The original 32 fits and original pool reproduced the saved prediction hashes and scores exactly. In the expansion, 2,560 distinct groups supply one calibration row each. The remaining 665 rows in those calibration groups are excluded. All 4,175 positive observations are accounted for. No identical predictor tuple crosses the calibration/evaluation boundary. The same evaluation outcomes are reused for all arms and budgets.

## Primary result

Transfer restricts the target search to permutations of powers (2,0,1) learned on diamonds. The comparison searches all nonnegative integer triples summing to three. Both estimate scale and select powers on the same eight rows. These are nested libraries. A manually chosen identical restriction would produce the same forecasts as transfer.

| Calibration blocks | Wins | Identical ties | Losses | Transfer minus cubic mean absolute log error |
|---|---:|---:|---:|---:|
| First 32, rescored on smaller pool | 6 | 23 | 3 | −0.001365 |
| Additional 288 | 65 | 198 | 25 | −0.001287 |
| All 320 | 71 | 221 | 28 | −0.001295 |

The mean absolute log error was 0.115551 versus 0.116846, **1.11% lower**. Mean absolute error on the stored numeric scale was 0.09282 versus 0.09357. All 221 ties had exactly equal prediction vectors. The median paired advantage was zero. Transfer won 71 of 99 non-ties (71.7%), or 22.2% of all fits. The two-sided exact sign test conditional on the shared evaluation pool gives p = 0.0000183 for non-ties.

Paired 95% percentile intervals for the difference in mean absolute log error, negative favoring transfer, used 5,000 draws with seed 73.

| Resampling unit | Interval |
|---|---|
| Calibration blocks | [−0.002043, −0.000532] |
| Shared test predictor groups | [−0.001527, −0.001076] |
| Both independently in each draw | [−0.002094, −0.000503] |

Group resampling keeps all records sharing an exact predictor tuple. These intervals do not account for dataset selection, related samples beyond identical predictors, or the previous choice of models. Repeated forecasts on a common pool are dependent.

## How much target data is available?

The same 2,560 calibration observations were merged into larger nested blocks. Lower mean absolute log error is better. Win/tie/loss counts compare transfer to cubic only.

| Rows per fit | Fits | Transfer | Cubic | Log regression | Wins / ties / losses |
|---:|---:|---:|---:|---:|---:|
| 8 | 320 | .115551 | .116846 | .139056 | 71 / 221 / 28 |
| 16 | 160 | .108498 | .109323 | .109200 | 29 / 120 / 11 |
| 32 | 80 | .106646 | .107087 | .102065 | 12 / 62 / 6 |
| 64 | 40 | .104554 | .105781 | .098511 | 5 / 35 / 0 |
| 128 | 20 | .103512 | .103496 | .096137 | 0 / 19 / 1 |

Transfer ranked first by average loss among the nine arms at 8 and 16 examples. Log regression ranked first at 32, 64 and 128. These are descriptive nested comparisons, not a validated cutoff for selecting models. Keep both methods as alternatives. The observation is consistent with a useful restriction in low-data settings. Superiority across scientific tasks and autonomous discovery remain untested.

## Reproduce

Use the [UCI archive](https://archive.ics.uci.edu/static/public/1/abalone.zip) from the [original protocol](../HOLDOUT.md). The member digest is checked by the original loader. Run inside this directory using Python 3.12, NumPy 2.3.5, SciPy 1.17 and pytest with fresh output directories. Prediction matrices can be regenerated locally.

```sh
export OPENBLAS_NUM_THREADS=1
python expand.py freeze /path/to/abalone.zip run
cmp run/lock.json locked/lock.json
python expand.py score /path/to/abalone.zip run
cmp run/results.json locked/results.json
cmp run/paired.json locked/paired.json
python -m pytest -q test_expand.py
```

The [plan](https://github.com/rishab2114/cross-engine/commit/530a14363e1892bfe2dedc98583c263ec8f30394) preceded fitting and [hashes](https://github.com/rishab2114/cross-engine/commit/7fa71c9c4b56c392559df5c9d8a26f13c433934b) preceded scoring. During initial validation the old assignment lists and new Python tuples compared unequal. Comparing their canonical JSON fingerprints resolved the representation mismatch without changing a model. Five tests passed. A second full execution reproduced the locked files byte for byte.
