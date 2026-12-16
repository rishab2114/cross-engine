import typed as T


def q(s):
    r = T.extract(s)
    assert len(r) == 1, (s, r)
    return r[0]


def test_mg_vs_g_is_a_scale_mismatch_not_a_match():
    assert T.compare(q("5 mg"), q("5 g")) == "scale_mismatch"
    assert T.compare(q("5000 mg"), q("5 g")) == "equivalent"
    assert T.compare(q("2 km"), q("2000 m")) == "equivalent"


def test_percent_is_not_percentage_points():
    assert T.compare(q("5%"), q("five percentage points")) == "percent_vs_percentage_point"
    assert T.compare(q("5 pp"), q("5 percentage points")) == "equivalent"


def test_opposite_signs():
    assert T.compare(q("+3 pp"), q("-3 pp")) == "sign_conflict"
    assert T.compare(q("3%"), q("−3%")) == "sign_conflict"


def test_same_number_different_estimand():
    a, b = q("12.5%"), q("12.5%")
    assert T.compare(a, b, "unmet demand", "unmet demand") == "equivalent"
    assert T.compare(a, b, "unmet demand", "pumping energy") == "estimand_mismatch"


def test_dimension_and_value():
    assert T.compare(q("5 mg"), q("5 s")) == "dimension_mismatch"
    assert T.compare(q("5 g"), q("6 g")) == "different_value"


def test_ranges():
    r = q("2-4 mg")
    assert (r.value, r.high) == (2e-3, 4e-3)
    assert T.compare(r, q("2 mg")) == "range_mismatch"
    assert T.compare(r, q("0.002 g to 0.004 g")) == "equivalent"
    assert T.compare(q("2-4 mg"), q("2-4 mg")) == "equivalent"


def test_extract_many_and_words():
    qs = T.extract("Rationing fell by five percentage points while energy rose 12.5% over 24 h.")
    dims = [x.dimension for x in qs]
    assert "percentage_point" in dims and "percent" in dims and "time" in dims
