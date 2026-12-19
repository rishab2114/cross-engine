# Can Cross Engine recover transferable structure?

19 December 2026 UTC • Development evidence • [First plan](PLAN.md) • [Follow-up holdback](HOLDOUT.md)

**The answer depends on the task.** M1 composed explicit quantitative rules correctly in controlled examples. A new operator learned a useful mathematical restriction from measurements in another field. The strongest controls reproduce much of that gain. This does not show autonomous discovery from scientific papers. The [six earlier proposals](../END_TO_END.md) still lack a supported transfer and a usable refutation test.

## Measurement transfer

I selected the datasets, measurement roles, transform family and controls. The software saw only numeric features and calibration outcomes during model fitting. It searched 64 integer exponent tuples for an expression of the form c × xᵃ × yᵇ × zᵈ. The scale is refit on each target. For all other axes the software enumerated assignments, including repeated axes where necessary. The target projections preserve only the mathematical pattern, with no assertion of shared physical mechanism.

[Diamond data](https://vincentarelbundock.github.io/Rdatasets/doc/ggplot2/diamonds.html) yielded **mass proportional to length² × depth** on 53,920 positive rows. The width exponent was zero. The product of all three dimensions was a close second, so the fit does not identify which dimensions matter causally. Multiplying and dividing the donor response by depth moved its exponent from 1 to 2 and 0. Shuffled labels selected all zeros. These are synthetic checks of the search, not physical interventions.

### First forecast holdbacks

The [challenge](challenge.py) was frozen with the forecast hashes in [1742a27](https://github.com/rishab2114/cross-engine/commit/1742a27028910847da86c306a70331e37707c439) before scoring. Each arm used eight calibration observations. Identical predictor groups stayed together. Lower mean absolute log error is better. [Detailed results](frozen/results.json).

| Target | Transfer | Unrestricted log regression | Target-only integer search | Fixed product geometry | Shuffled source |
|---|---:|---:|---:|---:|---:|
| Tree volume, 21 test | .07370 | .08687 | .07370 | .07370 | .53905 |
| Penguin mass, 334 test | .11740 | .14774 | .15696 | .15252 | .15802 |

* The familiar tree rule diameter² × height tied two controls. The R column called Girth actually contains diameter.
* Bill length × flipper length² beat all planned penguin baselines. A [post-hoc challenge](sensitivity.json) recovered the same formula using total degree three without seeing diamonds. Flipper length³ alone did better (mean absolute error 350 g versus 489 g). This motivated freezing stronger controls on another table.

### Follow-up on abalone whole weight

[Forecast commitments](abalone/lock.json) were saved in [b178d8a](https://github.com/rishab2114/cross-engine/commit/b178d8ad254a36bcb634a0cc1f602f9c3cc98f10) before scoring. Of 4,175 positive rows, 256 distinct measurement groups provided 32 disjoint sets of eight calibrations. We excluded other rows in those groups from testing. All fits shared 3,855 evaluation rows in 3,065 groups. We forecast recorded whole weight, not age. Scores in the original table scale should not be interpreted as unscaled physical units.

| Arm | Mean absolute log error | Transfer wins / ties / losses |
|---|---:|---:|
| Diamond exponent pattern | .10962 | — |
| All cubic terms | .11117 | 6 / 23 / 3 |
| Fixed three-axis product | .11366 | 23 / 0 / 9 |
| Target-only integer search | .11692 | 7 / 22 / 3 |
| Best single cube | .11735 | 26 / 0 / 6 |
| Log regression | .13953 | 24 / 0 / 8 |
| Shuffled donor or constant | .69518 | 32 / 0 / 0 |

Transferring total degree alone gave the identical library as the cubic control. The full donor pattern reduced the three-axis library to six permutations of (2,0,1). A manually chosen library of the same six patterns would give identical results. The experiment cannot demonstrate a unique benefit from accessing donor data.

The difference versus all cubic terms was −.00155 (about 1.4% lower loss). [Resampling evaluation groups](abalone/scores.json) gave a 95% interval of [−.00180, −.00131] conditional on the 32 fits. [Post-hoc resampling of calibration sets](abalone/calibration.json) gave [−.00357, +.00037] conditional on the shared test pool. These answer different questions. Neither accounts jointly for both sources of variation or for selecting datasets. The median paired gain was zero. No superiority claim.

## Independent check of the M1 implementation

The original M1 parser and composer ran on [12 constructed worlds](worlds.json), each with two partial laws, distractors, and five variants. It matched the expected quantitative prediction on the original, renamed and sign-intervened packets jointly in 12/12 worlds. Removing conversion arithmetic reduced joint matches to 2/12. M1 withheld a conditional answer in every conflict and missing-source case while retaining alternatives. The arithmetic control shares M1's parsing, matching and abstentions. Its comparison isolates conversion only. The same developer authored the simulator and scoring. This is visible-template regression evidence, not an independent scientific validation.

## Reproduce

Use the adjacent [M1 runtime](../m1_snapshot/discovery_lab) dependencies. This replay used Python 3.12, NumPy 2.3.5 and single-threaded OpenBLAS. Different linear algebra implementations may fail strict byte comparisons. No external model or paid inference is required. Source contents are checked by digest. Raw external datasets are excluded.

```sh
mkdir data
curl -fsSL https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/ggplot2/diamonds.csv -o data/diamonds.csv
curl -fsSL https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/datasets/trees.csv -o data/trees.csv
curl -fsSL https://raw.githubusercontent.com/mwaskom/seaborn-data/master/penguins.csv -o data/penguins.csv
curl -fsSL https://archive.ics.uci.edu/static/public/1/abalone.zip -o data/abalone.zip
bash replay.sh /tmp/cross-new-run data
python -m pytest -q test_discovery.py ../test_signed.py ../m1_snapshot/discovery_lab/test_m1.py
```

Sources include ggplot2 diamonds, R datasets [black cherry trees](https://vincentarelbundock.github.io/Rdatasets/doc/datasets/trees.html), [Palmer Penguins](https://allisonhorst.github.io/palmerpenguins/) via seaborn, and [UCI Abalone](https://doi.org/10.24432/C55C7W). The complete replay reproduced the archived scores and hashes. All 21 focused tests passed.

The next independent challenge should hide the choice of donor and variable correspondence, include plausible unrelated donors and evaluate under matched search budgets against a shape-only prior. Keep these spent development tables out of that confirmation.
