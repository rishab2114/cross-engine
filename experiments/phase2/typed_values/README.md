# Typed quantity fixtures (roadmap Phase 2A, numeric handling)

`typed.py` extracts quantities (value, sign, unit, range) and `compare` returns a named verdict instead of a similarity score. `test_typed.py` has 7 tests covering 5 mg vs 5 g, 5% vs five percentage points, opposite signs, same number with different estimand, dimension mismatch and ranges. Run: `cd experiments/phase2/typed_values && python -m pytest -q`.

**Scope and limits.** A fixture-level tool, not an extraction pipeline. Known gaps: a range with different units on its two ends ("1 g to 2 mg") takes the second unit; no denominators, conditions or equations; the estimand is supplied by the caller and compared as a lowercased string. "Equivalent" means the numbers agree, not that the science transfers. It has not been run on real papers, so no accuracy claim.
