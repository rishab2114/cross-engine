"""Regression tests for the 15 Dec /code-review findings (#1, #5, #7, #8, #10; #2-#4 live in
experiments/phase2/prediction_checks/test_checks.py)."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from discovery import llm, openalex as oa, retrieval_v2 as rv, sensitivity

ROOT = Path(__file__).resolve().parents[1]


def _c_job(tmp_path, monkeypatch, kind, uid):
    monkeypatch.setattr(llm, "JOBS", tmp_path / "jobs")
    llm.write_job(kind, "c00", "prompt", {"id_map": {"I1": uid}})
    out = tmp_path / "jobs" / f"{kind}_out"
    out.mkdir(parents=True)
    (out / "c00.json").write_text(json.dumps({"results": [{"item_id": "I1", "candidates": ["W1", "W2"],
                                                           "queries": ["q"]}]}))


def test_failed_lookup_is_an_uncached_error_not_ok(tmp_path, monkeypatch):  # review #1
    uid = "U1"
    _c_job(tmp_path, monkeypatch, rv.agentic_kind("selection"), uid)
    monkeypatch.setattr(rv, "units", lambda which: [{"uid": uid, "window": "pre2020"}])
    monkeypatch.setattr(rv, "_store_path", lambda which: tmp_path / "store.json")

    def get(path, params=None):
        if path.endswith("W2"):
            raise RuntimeError("transport")
        return {"id": "W1"}
    monkeypatch.setattr(rv.oa, "get", get)
    monkeypatch.setattr(rv, "_fmt", lambda ws: [{"id": w["id"], "year": 2010} for w in ws])
    res = rv.agentic_candidates("selection")[uid]
    assert res["status"] == "error" and res["lookup_errors"][0]["id"] == "W2"
    assert f"C::{uid}" not in json.loads((tmp_path / "store.json").read_text())  # retried next time

    monkeypatch.setattr(rv.oa, "get", lambda path, params=None: {"id": path.rsplit("/", 1)[-1]})
    res = rv.agentic_candidates("selection")[uid]
    assert res["status"] == "ok" and len(res["papers"]) == 2


def _api(monkeypatch, body):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "dummy")
    monkeypatch.setattr(llm.requests, "post", lambda *a, **k: SimpleNamespace(
        raise_for_status=lambda: None, json=lambda: body))


@pytest.mark.parametrize("body", [
    {"content": [{"text": '{"results": [1, 2'}], "stop_reason": "end_turn"},       # malformed
    {"content": [{"text": '{"results": []}'}], "stop_reason": "max_tokens"},        # truncated
])
def test_bad_api_reply_never_becomes_the_job_output(tmp_path, monkeypatch, body):  # review #5
    monkeypatch.setattr(llm, "JOBS", tmp_path)
    _api(monkeypatch, body)
    with pytest.raises(Exception):
        llm.run("k", "j", "prompt")
    assert llm.read_output("k", "j") is None
    assert llm.out_path("k", "j").with_suffix(".bad").exists()
    _api(monkeypatch, {"content": [{"text": '{"results": []}'}], "stop_reason": "end_turn"})
    assert llm.run("k", "j", "prompt") == {"results": []}  # the job stayed pending and recovers


def test_permanent_4xx_fails_fast_with_status(tmp_path, monkeypatch):  # review #7
    monkeypatch.setattr(oa, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(oa, "COST_LOG", tmp_path / "c.jsonl")
    calls = []

    def get(*a, **k):
        calls.append(1)
        return SimpleNamespace(status_code=400, headers={}, text="bad filter")
    monkeypatch.setattr(oa.requests, "get", get)
    monkeypatch.setattr(oa.time, "sleep", lambda s: None)
    with pytest.raises(oa.OpenAlexHTTPError) as e:
        oa.get("works", {"filter": "nope:1"})
    assert e.value.status == 400 and "bad filter" in str(e.value) and len(calls) == 1


def test_sensitivity_lists_matchers_only(tmp_path, monkeypatch):  # review #8
    monkeypatch.setattr(sensitivity, "DATA", tmp_path)
    for s in ["", "_A", "_widened", "_S1", "_S2", "_U", "_PROVISIONAL", "_A_PROVISIONAL"]:
        (tmp_path / f"labelled_pilot{s}.jsonl").write_text("")
    assert sorted(sensitivity.measurement_files("pilot")) == ["A", "fixed", "widened"]


def test_e01_self_test_requires_the_named_error(monkeypatch):  # review #10
    pytest.importorskip("ortools")
    sys.path.insert(0, str(ROOT / "experiments/phase2/e01"))
    import e01_trace as e
    cert = json.loads((ROOT / "experiments/phase2/e01/certificate.json").read_text())
    res = {"schedule": cert["schedule"], "makespan": cert["makespan"]}
    assert all(e.checker_self_test(res).values())
    # a checker that reports only unrelated errors must not pass the self-test
    monkeypatch.setattr(e, "check", lambda inst, r, **kw: ["something else"])
    assert not any(e.checker_self_test(res).values())
