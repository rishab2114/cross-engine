# Anchored exploration on fresh workloads

[Protocol](PLAN.md) · [Full loss matrices and portfolio results](results.json)

Each portfolio kept a familiar rule and had the same budget of three candidates. The broader search also tried rules that reversed one or more preferences. For example, one packing rule preferred bins with less free space and more items. We scored the exact expectation across all draws, based on choices made on five development cases.

|Selector|NASA July misses over 61,440 requests|OR-Library binpack2 bins over 15 instances|
|---|---:|---:|
|Primitives, selected on development|21,499|1,629|
|Anchor and two positive combinations|21,499|1,623|
|Anchor and two signed combinations|21,499|1,621.07|
|Fixed anchor|21,499|1,619|

Lower is better. All 120 signed cache portfolios kept frequency. It also had the fewest misses of any tested rule. ARC had 23,610 misses and CAR had 23,259. The candidates keep statistics for every observed key, so these comparisons concern misses at equal resident capacity. Metadata and CPU budgets differ.

In packing, 105 of 120 signed portfolios beat the development-selected primitive, and 15 tied it. The primitive selector chose First Fit. Against the fixed Best Fit anchor, 91 signed portfolios tied and 29 lost. One signed rule matched Best Fit's total after evaluation. No signed rule beat it. Offline First Fit Decreasing used 1,554 bins and the published reference totals 1,532. The stronger anchor explains the apparent benefit over primitive selection in these cases.

Both benchmarks are fresh samples of previously used task families. I chose the anchor and the signed search space using prior work. All candidates are compositions of supplied operations. This experiment leaves the value of open-ended proposals outside that vocabulary unresolved.

## Replay

Use Python 3.12 and the dependencies and setup from [the parent benchmark](../RUN.md). The script imports the frozen packing reference from the parent directory and cache policies from open_discovery/evolution. Add both directories to PYTHONPATH. Run in a fresh folder so results.json can be created.

```sh
curl -fSL https://ita.ee.lbl.gov/traces/NASA_access_log_Jul95.gz -o july.gz
curl -fSL https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/binpack2.txt -o binpack2.txt
python explore.py
python -m pytest -q test_explore.py
```

Two tests passed. They check equivalence of the positive rules with earlier implementations and confirm that evaluation scores cannot break a development tie. Each row in loss_matrix contains the five development losses followed by 15 evaluation losses.
