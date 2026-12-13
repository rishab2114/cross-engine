# From separate scientific observations to testable combinations

Development prototype · 13 December 2026 · parent 8e3b998

[Generated portfolio](PORTFOLIO.md) · [All scenarios](results.json) · [Independent calculation](validation.json) · [Source removal](controls.json) · [Plan](PLAN.md)

## What the program decides

The objective is higher instantaneous DC output on a fixed 400 W nameplate installation. A researcher supplies the domain vocabulary, selected evidence, allowable interventions, equations and scenario bounds. No pair, path, final direction, interaction or threshold is supplied. The program extracts directed relations, links variables by role through equations, generates single and paired interventions, branches on conflicting directions, checks units and bounds, computes comparisons and writes a proposed experiment for each variant. It retains negative and uncertain cases. The text generator is a deterministic template. No paid inference, fine-tuning or autonomous literature expansion.

The engine uses [typed arithmetic expressions](pv.json) without evaluating source code from documents. Its dimensional check distinguishes power, area, velocity, time and temperature interval exponents. Absolute Celsius and changes require correct human role declarations. This is not a complete units or symbolic reasoning system. One equation per output, no cycles, one or two actions, independent additive input changes. Do not extrapolate this exhaustive grid to large libraries. A second test in [test_composer.py](test_composer.py) switches to a constructed batch-computing problem with different equations and a minimization objective.

## Concrete result and its failure condition

Scenario 6882b7a2e572 emerged from three observations. [Tree cover and air temperature](https://doi.org/10.1080/23744731.2025.2587289), [trees and street wind](https://doi.org/10.1115/FEDSM2014-21566), and [wind catchers in street canyons](https://doi.org/10.3390/ATMOS8090159) provide candidate directions. A [scaled canyon study](https://doi.org/10.5194/icuc12-170) suggests warming above the canopy. The program also retains that alternative. [Annual building irradiation](https://doi.org/10.5194/isprs-annals-xii-4-w1-2026-243-2026) cannot serve as instantaneous module irradiance. That edge stays unmapped.

At 32 °C, 2 m/s and 800 W/m², modeled output is 284.566 W. At one deliberately selected grid point, assume canopy lowers module-height air temperature by 2 °C and wind by 0.5 m/s, and a wind catcher adds 1 m/s. No paper establishes these joint changes. The selected grid point illustrates a reversal and is neither an average nor a forecast.

|Arm|Predicted change vs control|
|---|---:|
|Canopy alone|−0.008 W|
|Wind catcher alone|+3.978 W|
|Both|+4.711 W|

The interaction is +0.740 W beyond additive changes. The increment over the stronger arm is +0.733 W. Holding the wind catcher alone at 800 W/m², the combined arm loses its advantage at a uniform loss of about 2.21 W/m², just 0.28%. Its gain over untreated control vanishes at 14.20 W/m² loss. This is a small tolerance for a design involving shade. The interaction is positive in all 27 nominal cooling settings, yet only 9 outperform both single actions. Positive interaction alone is a poor acceptance rule. Grid counts are not probabilities. Void decks and wind catchers have identical numerical effects under the supplied input assumptions. The model cannot tell which works better.

**Proposed falsification.** Before hardware deployment, test matched modules or a calibrated microclimate model in randomized repeated blocks with four arms. Measure module-height dry bulb and airflow, effective and incident irradiance, cell temperature and DC power simultaneously. Match geometry, load point, module type and weather interval. Predefine paired joint-minus-best-single and factorial interaction contrasts. Establish the input effects first. If shading differences or instrumentation uncertainty exceed the small predicted advantage, report the transfer as unresolved. The uniform flux stress is not a partial-shading or mismatch model.

## Audit and limitations

[Five SciSpace queries](search.json) yielded 36 screened records. The [abstract audit](abstract_audit.json) used 36 connector abstract fields, two exact title-and-text repeats plus one DOI repeat flagged, 293 sentence records retained, nine extracted relations and the same 14 scenario IDs as the short [excerpt set](sources.json). Scope notes were assigned manually to excerpts. Offsets refer to stripped abstract text and to the local snippet for excerpt runs. Duplicate candidates are flagged rather than establishing version identity. The config and excerpts were developed after reading these sources. This is in-sample agreement, not independent extraction accuracy. No full abstracts redistributed. Some sentences describe recommendations rather than measured effects. Signed relation extraction uses a small lexicon and limited negation rules. Unrecognized sentences abstain. Outputs are unreviewed hypotheses.

No selected excerpt directly states an intervention effect on DC output. Five single-action variants and nine paired variants were generated. Removing the canopy wind source changes the relevant paths and IDs. ID disappearance is not proof that every related hypothesis vanishes. The three mapped input effects are not demonstrated at a common site, height or time. The working proxy equates cell and module temperature and assumes effective irradiance equals plane-of-array irradiance. Open-rack Faiman coefficients require calibration for other settings.

[Verification](verify.py) compared 331 calculations, including a 252-point input grid, against [pvlib Faiman](https://github.com/pvlib/pvlib-python/blob/v0.13.1/pvlib/temperature.py#L435) and [PVWatts DC](https://github.com/pvlib/pvlib-python/blob/v0.13.1/pvlib/pvsystem.py#L2863). Maximum discrepancy below 1e-12 W. The stronger-arm margin at the example stays positive in 27 assumed coefficient combinations at fixed irradiance. This checks implementation consistency with the same equations, not physical validity. Sources include [Faiman 2008](https://doi.org/10.1002/pip.813) and [Dobos 2014](https://pvwatts.nrel.gov/downloads/pvwattsv5.pdf).

[Two follow-up searches](prior.json) found closely related work. Abstracts reviewed include [barriers and PV cooling](https://doi.org/10.1063/5.0177420), [PV and roof greenery arrangement](https://doi.org/10.1051/e3sconf/202671403001) and [tree shading on building-integrated PV](https://doi.org/10.3929/ethz-b-000647167). These overlap materially. No claim of novelty, field validation or discovery superiority. Screen exact combinations and adverse effects with independent reviewers before proposing a field trial.

## Reproduce or adapt

Run from this directory with Python 3.12. Core composition needs only the standard library. To extend it, supply a JSON array of evidence records with unique id, scope and excerpt, plus the model registry in the format of pv.json. For authorized local abstract records use --abstracts with id, title, abstract and optional doi and url. Source papers do not execute code. Provide a zero stress setting and bounded steps. Use trusted local configuration.

```sh
python experiment.py pv.json sources.json > /tmp/proposals.json
cmp /tmp/proposals.json results.json
python report.py > /tmp/portfolio.md
python verify.py
python -m pytest -q test_composer.py
```

report.py regenerates controls.json. verify.py reads stored results and needs pvlib 0.13.1 and scipy 1.17.0. The previous suite plus nine new tests passed (92 total with GRAPH source on PYTHONPATH). No frozen study files or Claude jobs changed. Next milestone is a blind cross-domain test with source selection, target effects, admissible mappings and negative controls supplied independently of the composer developer.
