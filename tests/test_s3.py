"""Amendment 9: S3 descriptive quote-strength sensitivity."""
import json

from discovery import main_run as mr
from discovery import s3


def test_quote_strength_rules():
    a, b = "electric bicycles", "peer influence"
    assert s3.quote_strong("Peer influence strongly predicts adoption of electric bicycles among commuters", a, b)
    assert not s3.quote_strong("Electric bicycles and peer influence", a, b)               # < 6 content tokens
    assert not s3.quote_strong("Adoption of electric bicycles rose sharply among urban commuters", a, b)  # one concept
    assert s3.quote_strong("Influences of peers drive uptake of bicycles that are electric in cities", a, b)  # stems, any order


def test_negation_flag():
    a, b = "ceo duality", "corporate scandals"
    assert s3.negation_flag("We find no link between CEO duality and corporate scandals in our sample", a, b)
    assert not s3.negation_flag("CEO duality increases the incidence of corporate scandals across firms", a, b)


def _f(quote, quote_ok=True, paper="W1"):
    return {"A": "match", "A_paper": "W1", "J1": {"match": True, "quote_ok": quote_ok, "paper_id": paper, "quote": quote}}


def test_s3_is_s2_plus_quote_strength_and_never_queues_work():
    c = ("ceo duality", "corporate scandals")
    strong = "Firms with CEO duality experience more corporate scandals than firms with separated roles"
    assert mr.unit_state(_f(strong), "S3", c)[0] == "match"
    assert mr.unit_state(_f("CEO duality"), "S3", c)[0] == "nomatch"
    assert mr.unit_state(_f(strong, quote_ok=False), "S3", c)[0] == "nomatch"      # S3 implies S2
    assert mr.unit_state({"A": "match", "A_paper": "W1"}, "S3", c) == ("pending", "J1")
    assert "S3" not in mr.RULES                                                    # planner unchanged


def test_label_writes_s3_and_negation_audit(tmp_path, monkeypatch):
    monkeypatch.setattr(mr, "DATA", tmp_path)
    rows = [{"a": "ceo duality", "b": "corporate scandals", "a_raw": "x", "b_raw": "y", "qid": "q", "method": "G"}]
    monkeypatch.setattr(mr, "read_jsonl", lambda p: rows)
    neg = "We find no link between CEO duality and corporate scandals in this large panel"
    F = {"ceo duality || corporate scandals::pre2020": {"A": "no_match", "C": "no_match"},
         "ceo duality || corporate scandals::post2019": _f(neg)}
    monkeypatch.setattr(mr, "facts", lambda: (F, {}))
    monkeypatch.setattr(mr, "require_complete_generation", lambda: {})
    s = mr.label()
    assert s["S2"]["hits"] == 1 and s["S3"]["hits"] == 1 and s["S3_negation_flagged"] == 1
    assert (tmp_path / "labelled_main_S3.jsonl").exists()
    audit = json.loads((tmp_path / "s3_negation_audit_main.json").read_text())
    assert audit["flagged"] == 1 and audit["human_sample"][0]["quote"] == neg


def test_reversal_check_reports_s3_but_never_binds():
    t = lambda d, sig=False: {"mean_diff": d, "verdict": "a beats b" if sig else "no detectable difference"}
    comps = {"primary": {"G_vs_R": t(0.1, True)}, "S1": {"G_vs_R": t(0.1)}, "S2": {"G_vs_R": t(0.1)},
             "S3": {"G_vs_R": t(-0.1)}}
    r = mr.reversal_check(comps)["by_comparison"]["G_vs_R"]
    assert r["status"] == "consistent" and r["S3_differs"] and not r["inconclusive"]


def test_incomplete_s3_is_reported_as_bounds_and_never_blocks_the_report(tmp_path, monkeypatch):
    """S3 queues no work (Amendment 9), so it can stay undetermined; binding rules still must be complete."""
    from discovery import analysis
    test = {"mean_diff": 0.0, "verdict": "no detectable difference"}
    lab = {k: {"ideas": 2, "undetermined": 0} for k in ("primary", "S1", "S2", "primary_U")}
    lab["S3"] = {"undetermined": 3, "mean_hit_rate_bounds": {"G": [0.1, 0.2]}}
    seen = []
    monkeypatch.setattr(mr, "require_complete_generation", lambda: {"ideas_file_sha256": "x"})
    monkeypatch.setattr(mr, "label", lambda: lab)
    monkeypatch.setattr(analysis, "run", lambda q, suffix="": seen.append(suffix) or {
        "mean_hit_rate": {}, "primary_G_vs_R": test, "key_secondary": {}})
    monkeypatch.setattr(mr, "judge_agreement", lambda: {"pending": 0, "rejudged": 1, "sample_lists": 1})
    monkeypatch.setattr(mr, "DATA", tmp_path)
    monkeypatch.setattr(mr, "RECEIPT_FILE", tmp_path / "r.json")
    r = mr.report()
    assert "_S3" not in seen and r["results"]["S3"] == lab["S3"]
    assert r["reversal_check"]["by_comparison"]["G_vs_R"]["S3_differs"] is None

    lab["S2"] = {"undetermined": 1}
    import pytest
    with pytest.raises(mr.IncompleteGeneration):
        mr.report()


def test_label_gives_s3_bounds_when_a_weak_quote_exposes_an_unsearched_window(tmp_path, monkeypatch):
    monkeypatch.setattr(mr, "DATA", tmp_path)
    rows = [{"a": "ceo duality", "b": "corporate scandals", "a_raw": "x", "b_raw": "y", "qid": "q", "method": "G"}]
    monkeypatch.setattr(mr, "read_jsonl", lambda p: rows)
    F = {"ceo duality || corporate scandals::pre2020": _f("CEO duality"),   # S2 match, too weak for S3
         "ceo duality || corporate scandals::post2019": {}}                  # never searched
    monkeypatch.setattr(mr, "facts", lambda: (F, {}))
    monkeypatch.setattr(mr, "require_complete_generation", lambda: {})
    s = mr.label()
    assert s["S2"]["undetermined"] == 0 and s["S3"]["undetermined"] == 1
    assert s["S3"]["mean_hit_rate_bounds"]["G"] == [0.0, 0.1]
