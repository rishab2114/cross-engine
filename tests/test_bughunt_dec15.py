"""Regression tests for the 15 Dec bug hunt."""
import json

import pytest

from discovery import llm, openalex as oa


def test_missing_cost_header_is_charged_not_free(tmp_path, monkeypatch):
    monkeypatch.setattr(oa, "COST_LOG", tmp_path / "c.jsonl")
    oa._log_cost("works", {"filter": "title_and_abstract.search:x"}, None)
    oa._log_cost("works/W1", {}, None)
    oa._log_cost("works", {"filter": "x"}, "0.001")
    rows = [json.loads(l) for l in (tmp_path / "c.jsonl").open()]
    assert [r["cost_usd"] for r in rows] == [0.001, 0.0, 0.001]
    assert rows[0].get("estimated") and not rows[2].get("estimated")


def test_cap_trips_even_when_header_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(oa, "COST_LOG", tmp_path / "c.jsonl")
    for _ in range(901):
        oa._log_cost("works", {"filter": "title_and_abstract.search:x"}, None)
    with pytest.raises(oa.BudgetExceeded):
        oa.check_budget()


def test_paid_response_is_cached_before_the_ledger_write(tmp_path, monkeypatch):
    monkeypatch.setattr(oa, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(oa, "COST_LOG", tmp_path / "nope" / "c.jsonl")
    (tmp_path / "nope").write_text("a file, so the ledger directory cannot be created")

    class R:
        status_code, headers = 200, {"X-RateLimit-Cost-USD": "0.001"}
        def json(self): return {"results": [1]}
    monkeypatch.setattr(oa.requests, "get", lambda *a, **k: R())
    with pytest.raises(oa.BudgetExceeded):
        oa.get("works", {"filter": "x"})
    assert list((tmp_path / "cache").glob("*.json")), "the paid response was thrown away"


def test_strict_provenance_refuses_missing_or_unhashed_jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "JOBS", tmp_path)
    llm.check_provenance("k", "j1")                      # legacy default: silent pass
    with pytest.raises(llm.JobConflict):
        llm.check_provenance("k", "j1", strict=True)     # nothing on disk
    llm.write_job("k", "j2", "prompt", {"a": 1})
    llm.check_provenance("k", "j2", strict=True)         # hashed job passes
    sc = tmp_path / "k_meta" / "j2.json"
    meta = json.loads(sc.read_text()); meta.pop("_prompt_sha256"); sc.write_text(json.dumps(meta))
    with pytest.raises(llm.JobConflict):
        llm.check_provenance("k", "j2", strict=True)
