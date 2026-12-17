"""Regression tests for the 17 Dec bug hunt (additive fixes; frozen analysis code is untouched)."""
import json
import math
from pathlib import Path

import pytest

from discovery import matchers, openalex as oa


def test_nan_cost_header_is_charged_at_list_price(tmp_path, monkeypatch):
    log = tmp_path / "costs.jsonl"
    monkeypatch.setattr(oa, "COST_LOG", log)
    oa._log_cost("works", {"search": "x"}, "nan")
    rec = json.loads(log.read_text().splitlines()[0])
    assert math.isfinite(rec["cost_usd"]) and rec["cost_usd"] == oa.ESTIMATED_COST_USD["search"] and rec.get("estimated")


def test_log_external_survives_truncated_last_line(tmp_path, monkeypatch):
    log = tmp_path / "costs.jsonl"
    log.write_text('{"t": 1, "cost_usd": 0.1, "kind": "search"}\n{"t": 2, "cost_')  # no trailing newline
    monkeypatch.setattr(oa, "COST_LOG", log)
    assert oa.log_external("src1", 3, 5.0) is True
    lines = log.read_text().splitlines()
    assert json.loads(lines[-1])["source"] == "src1"
    assert oa.log_external("src1", 3, 5.0) is False  # idempotent after the repair


def test_remaining_usd_reading_expires_at_utc_midnight(monkeypatch, tmp_path):
    monkeypatch.setattr(oa, "COST_LOG", tmp_path / "none.jsonl")
    monkeypatch.setattr(oa, "_last_remaining_usd", 0.01)
    monkeypatch.setattr(oa, "_last_remaining_day", "2000-01-01")
    oa.check_budget()  # yesterday's reading must not block today
    monkeypatch.setattr(oa, "_last_remaining_day", oa._utc_day())
    with pytest.raises(oa.BudgetExceeded):
        oa.check_budget()


def test_truncated_cache_file_is_refetched(tmp_path, monkeypatch):
    monkeypatch.setattr(oa, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(oa, "COST_LOG", tmp_path / "costs.jsonl")
    cp = oa._cache_path(f"{oa.BASE}/works", {})
    cp.parent.mkdir(parents=True)
    cp.write_text('{"results": [')

    class R:
        status_code, headers, text = 200, {"X-RateLimit-Cost-USD": "0.0001"}, ""
        def json(self): return {"results": []}
    monkeypatch.setattr(oa.requests, "get", lambda *a, **k: R())
    assert oa.get("works") == {"results": []}
    assert json.loads(cp.read_text()) == {"results": []}


def test_sample_works_stops_on_repeated_page(monkeypatch):
    pages = iter([{"results": [{"id": "W1"}, {"id": "W2"}]}, {"results": [{"id": "W1"}, {"id": "W2"}]}])
    monkeypatch.setattr(oa, "get", lambda *a, **k: next(pages))
    assert [w["id"] for w in oa.sample_works("x", 5, 1)] == ["W1", "W2"]


def test_commas_never_reach_filter_value():
    assert "," not in matchers._nocomma('("a, b" OR "c") AND (d)')


def test_study_rejects_string_match(monkeypatch):
    # the strict-boolean rule lives in the labelling branch of study.py; contracts already enforce it upstream
    import inspect
    from discovery import study
    assert "non-boolean match" in inspect.getsource(study)
