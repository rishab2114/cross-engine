# M1 and Phase 2 development replay

19 December 2026 UTC. The replay joins a frozen 100-work corpus, the staged hybrid M1 runtime, Phase 2B annotations and local generation receipts. The two extraction streams have separate provenance. Neither a new independent benchmark nor a completed scientific exit is claimed.

## Recheck of the six proposals

I checked the original proposals against the source passages and abstracts again. The earlier “0/6” means zero complete proposals under a developer rubric. The rubric requires a donor output, a target that could use it, an explicit transfer mapping and a result that would refute the prediction. It does not measure a population rate. I am the same reviewer. A second assessment by me cannot supply independent agreement.

| Case | Assessment |
|---|---|
| Inflation base | Same work. The first atom states a research aim. The model borrows the second atom's finding. A third ID does not explain the mechanism. |
| Inflation repeat | Same work. Its proposed refutation restates the prediction. |
| Inflation swap | Different works, but eight fields contain only identifiers. |
| Traffic base | Same work. The cost model comes from a third source. The entire falsifier is “no”. |
| Traffic repeat | The target discusses combining evaluations. The claimed geographic data input comes from the donor. Its description is repeated as the falsifier. |
| Traffic swap | The most promising lead. Both evaluation and cost modelling appear in the evidence. The bridge is only “C2” and the falsifier names a model. There is no mapping from evaluation outputs to cost terms. |

All twelve pointers resolve by construction. Three pairs use different works. In four additional local generations, changing only display order to 4,2,5,1,3 changed all four ordered selections. Slot letters and numbers, content, grammar, model hash and seed were preserved. One response selected D2 twice. This single permutation of two spent questions is diagnostic. See [answers](reordered.json), [mapping](replay_summary.json) and the [earlier source audit](ATOM_REFERENCES.md).

## What the end-to-end run established

1. **M1.** The [runtime snapshot](m1_snapshot/) comes from the isolated hybrid Git index on codex/m1-canonical-dec15. I recovered the staged versions without modifying the damaged working copy. Only the files needed for the core replay and controlled tests were copied. That excludes inaccessible unstaged changes. The original 100 abstracts produced 673 spans and eight mapped transformations (seven procedures and one signed link). Of 86 proposals, 56 were unresolved sequences, 28 were analogies and two were speculative. There were no conditional predictions on these papers. The [dense run](m1_run.json) used BGE ONNX and the lexical replay produced the same aggregate counts. These counts do not compare ranking quality. The broader staged suite passed 31 tests, including 11 in the bundled core. The 120 intervention and 122 mathematical fixtures had zero errors. These are constructed regression cases.
2. **2A and 2B.** The independent Phase 2B stream starts from 202 previously extracted atoms for the same papers. It rechecks version, span offsets and pointers. A narrow new clause parser found four signed relationships across three works. Matching the output and next input by exact wording produced three speculative two-edge paths. Scientific conditions remain unresolved. The parser and the US experiment adapter were designed after inspecting the data. The parser is not general scientific extraction. This was a developer-assisted transfer, separate from the six proposals above.
3. **Evidence controls.** I rescored saved PL-Marker-port candidates and rankings on the spent 12-work SciERC subset, checking versions, token boundaries, direction and candidate equality. Of 3,150 substitutions, 982 had both directed edges and only five also had both Method and Task types at both ends. Typed and typed-plus-dense each found 4/5 in the first 20 (20% precision, 80% recall). Dense alone found seven pairs with both edges, none with full typing. This measures supporting annotations only. [Scores and input hashes](evidence_results.json). No new extractor training or independent transfer labels.
4. **2C.** All three paths survive. The local advisory ranker gave positional order 1,3,2 twice when display order was reversed. Its preferred path changed and its remarks were incomplete. [Raw answers](advice.json). The local prior-art screen compares both directed steps against the four extracted relationships, including a rate/rates suffix normalization. It ignores sign and timing for screening. The [Turkish paper](https://openalex.org/W2093689735) already discusses both directions of the inflation feedback loop. Thus at least the broad relationship has precedent. Exact US forecasting protocol novelty is unknown. The Canadian output-gap chain has only partial coverage here. No global novelty verdict.

## Executable transfer and stronger controls

The [Iranian source](https://openalex.org/W2263203570) reports higher inflation associated with greater uncertainty. The Turkish study reports a negative reverse effect. I adapted these signs to quarterly US data. This changes country, timescale, estimator and measurement. Absolute one-step forecast error is a noisy realized proxy for uncertainty. It is not a GARCH conditional variance. The quarterly timing is an assumption.

The [Statsmodels dataset](https://github.com/statsmodels/statsmodels/blob/main/statsmodels/datasets/macrodata/macrodata.csv) is checked by Git blob ID. Drop the initial undefined growth observation. At each origin, fit an expanding AR(1) with intercept. The proxy at time t is its absolute forecast error using data through t−1. Forecast t+1 using only data through t. The forward regression predicts the proxy from inflation, constrained to nonnegative slope. The reverse regression adds the current proxy to inflation AR(1), allowing only a negative coefficient. The joint rule uses the reverse adjustment only if the forward sign agrees. Both signs agreed at all 102 origins, so the joint rule and unrestricted augmented regression made identical predictions. This does not show added value from sign constraints. Evaluation covers 1984Q2–2009Q3, using retrospective data rather than real-time vintages.

| Outcome | Forecast | Mean absolute error |
|---|---|---:|
| Inflation | AR(1) | 1.701 |
| Inflation | Joint or unrestricted | 1.788 |
| Inflation | Persistence | 1.829 |
| Absolute forecast error | Expanding mean | 1.416 |
| Absolute forecast error | Inflation-based forward link | 1.335 |
| Absolute forecast error | Last error magnitude | 1.274 |
| Absolute forecast error | AR(1) on error magnitudes | 1.255 |

[Paired effects](signed.json). Positive differences mean worse forecasts. Joint minus AR(1) was +0.087 [0.036, 0.150]. Forward minus mean was −0.081 [−0.138, −0.017]. After adding the stronger error AR(1) control, forward minus error AR(1) was +0.079 [−0.040, 0.250]. These descriptive 95% intervals use 4,000 paired circular block resamples of length eight, seed 71. They do not account for selection, model fitting uncertainty or structural breaks. Retain the simple baseline. No superiority or causality claim.

## Reproduce

Use Python 3.12. Install the dependencies listed in m1_snapshot/discovery_lab/requirements.txt. With the GitHub checkout, run from this directory using fresh output directories. The default replays recorded model calls without a service. It also generates the full M1 portfolio, bindings, database, six shuffled review forms, all signed paths, per-origin predictions and diagnostics. The anonymized ordering hides condition labels but text can reveal source identity. Use independent reviewers and keep prior ratings private.

```sh
curl -fL https://raw.githubusercontent.com/statsmodels/statsmodels/main/statsmodels/datasets/macrodata/macrodata.csv -o macro.csv
python end_to_end.py macro.csv run01
python -m pytest -q test_signed.py m1_snapshot/discovery_lab/test_m1.py
# Optional dense model and saved canonical inputs, see evidence_results.json for hashes
python end_to_end.py macro.csv run02 --dense /path/bge.onnx /path/bge.json --scierc /path/m1-test.json /path/transfer.all.json /path/orders.json
# Optional regeneration with original GGUF, llama-cpp-python 0.3.38
python order_check.py /path/qwen.gguf /tmp/order-new
python advisory.py run01/signed.json /path/qwen.gguf /tmp/rank-new
```

The optional SciERC inputs are from the separate hybrid workspace and are not redistributed. The dense run was completed before adding the stronger forecast controls and prior-art screen. I reran the final integrated pipeline with lexical M1, including those additions and SciERC rescoring. The paired review inputs and SciERC metrics matched across the two runs. The dense model was not rerun after these final additions.

## Remaining scientific exit criteria

The [roadmap](../../../docs/CROSS_ENGINE_EXECUTION_ROADMAP_2026-12-10.md) calls for independently annotated cross-topic extraction and retrieval, hidden transfer recovery and prospective evaluation under equal budgets, and blind human comparisons of ranking and prior-art precision. These are open. The above data are spent. No fresh matched graph-versus-graph-free or external product comparison was conducted. Preserve Claude's original stopping decision. Phase 1 and its protected holdouts were not accessed for scoring. Do not promote this prototype to autonomous operation.
