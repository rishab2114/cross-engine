import verify as V

TXT = "Pressure-dependent demand cut unmet demand by 12.5% in Net3 over 24 h."
SRC = {"p1": {"s1": TXT}}
H = V.sha256(TXT)


def rec(**kw):
    base = {"packet_id": "p1", "source_id": "s1", "source_hash": H, "span_start": 0, "span_end": len(TXT),
            "value": 12.5, "unit": "percent", "population": "Net3", "comparator": "demand-driven",
            "outcome": "unmet demand", "contrast_matches": "unclear", "status": "observed"}
    base.update(kw)
    return base


def test_observed_ok():
    r = V.check(rec(), SRC)
    assert r["ok"], r


def test_value_outside_span_fails():
    r = V.check(rec(span_start=0, span_end=20), SRC)
    assert not r["ok"] and any("does not appear" in e for e in r["errors"])


def test_hash_and_bounds():
    assert not V.check(rec(source_hash="0" * 64), SRC)["ok"]
    assert not V.check(rec(span_end=10_000), SRC)["ok"]


def test_status_consistency():
    assert not V.check(rec(status="guess"), SRC)["ok"]                      # guess with a span
    assert V.check(rec(status="guess", span_start=None, span_end=None), SRC)["ok"]
    assert not V.check(rec(status="unknown", span_start=None, span_end=None), SRC)["ok"]  # unknown with value
    assert not V.check(rec(status="observed", span_start=None, span_end=None), SRC)["ok"]
    assert V.check(rec(status="derived", value=99), SRC)["ok"]               # derived need not appear verbatim


def test_contrast_and_units():
    r = V.check(rec(contrast_matches="yes"), SRC)
    assert r["ok"] and r["warnings"]
    assert not V.check(rec(contrast_matches="maybe"), SRC)["ok"]
    assert V.norm_unit("percentage points") == "pp" and V.norm_unit("furlongs") is None


def test_missing_field():
    r = rec()
    del r["population"]
    assert not V.check(r, SRC)["ok"]
