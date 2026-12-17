"""End-to-end fixtures for the Codex 27 Nov audit findings (P1 x4), through the ordinary main_run entry points.
Temporary directories only; OpenAlex lookups and judges are mocked. No network."""
import json

import pytest

from discovery import analysis, llm
from discovery import main_run as mr

QS = [{"qid": "q1"}, {"qid": "q2"}]


@pytest.fixture
def env(tmp_path, monkeypatch):
    data = tmp_path / "data"
    (data / "b_ideas").mkdir(parents=True)
    monkeypatch.setattr(llm, "JOBS", tmp_path / "jobs")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    for mod in (mr,):
        monkeypatch.setattr(mod, "DATA", data)
    monkeypatch.setattr(mr, "STORE", data / "main_candidates.json")
    monkeypatch.setattr(mr, "MANIFEST_FILE", data / "main_generation_manifest.json")
    monkeypatch.setattr(mr, "questions", lambda qset: QS)
    return data


def _gen(data, skip=(), short=()):
    """Write generation jobs/outputs for q1,q2 x G,P,R,RN and B files; plus the ideas file."""
    rows = []
    for q in QS:
        for m in mr.METHODS_LLM:
            jid = f"{q['qid']}__{m}"
            cands = [{"a": f"a{i}", "b": f"b{i}"} for i in range(10)] if m in ("G", "P") else []
            llm.write_job("gen", jid, f"prompt {jid}", {"candidates": cands})
            n = 30 if m == "RN" else 10
            if jid not in skip:
                p = llm.out_path("gen", jid)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps({"ideas": [{"a": f"a{i}", "b": f"b{i}", "hypothesis": "h"} for i in range(n)]}))
            k = 8 if (m == "RN" or jid in short) else 10  # RN filter can leave legitimately empty slots
            rows += [{"qid": q["qid"], "method": m, "rank": r + 1, "a": f"a{r}", "b": f"b{r}",
                      "a_raw": f"a{r}", "b_raw": f"b{r}"} for r in range(k)]
        (data / "b_ideas" / f"{q['qid']}.json").write_text(json.dumps([{"a": "x", "b": "y", "hypothesis": "h"}]))
        rows += [{"qid": q["qid"], "method": "B", "rank": r + 1, "a": f"a{r}", "b": f"b{r}",
                  "a_raw": f"a{r}", "b_raw": f"b{r}"} for r in range(10)]
    with (data / "ideas_main.jsonl").open("w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


# ---------------------------------------------------------------- P1-1: absent / partial / stale input
def test_missing_input_is_never_complete(env, monkeypatch):
    with pytest.raises(mr.IncompleteGeneration):
        mr.label()
    monkeypatch.setattr(analysis, "read_jsonl", lambda p: [])
    with pytest.raises(mr.IncompleteGeneration):
        analysis.run("main")


def test_partial_generation_is_refused(env):
    _gen(env, skip={"q2__R"})
    man = mr.build_manifest()
    assert not man["complete"] and man["status_counts"]["pending"] == 1 and man["slots"]["missing_job"] == 10
    with pytest.raises(mr.IncompleteGeneration):
        mr.label()


def test_complete_manifest_then_stale_input(env):
    _gen(env)
    man = mr.build_manifest()
    assert man["complete"] and man["slots"]["filled"] + man["slots"]["empty_by_rule"] == 2 * 5 * 10
    assert man["slots"]["empty_by_rule"] == 4  # RN legitimately short by 2 in each question
    mr.require_complete_generation()
    with (env / "ideas_main.jsonl").open("a") as fh:
        fh.write(json.dumps({"qid": "q1", "method": "G", "rank": 99, "a": "z", "b": "w"}) + "\n")
    with pytest.raises(mr.IncompleteGeneration):
        mr.require_complete_generation()  # stale: ideas changed after the manifest


def test_swapped_generation_output_or_baseline_is_stale(env):
    """An output copied over another job's output parses fine, so the manifest's per-output hashes must catch it."""
    _gen(env)
    mr.build_manifest()
    llm.out_path("gen", "q1__G").write_text(llm.out_path("gen", "q2__G").read_text().replace("h", "h2"))
    with pytest.raises(mr.IncompleteGeneration, match="q1__G"):
        mr.require_complete_generation()
    _gen(env)
    mr.build_manifest()
    (env / "b_ideas" / "q2.json").write_text(json.dumps([{"a": "p", "b": "q", "hypothesis": "h"}]))
    with pytest.raises(mr.IncompleteGeneration, match="B:q2"):
        mr.require_complete_generation()


def test_invalid_or_placeholder_output_is_not_valid(env):
    _gen(env)
    llm.out_path("gen", "q1__G").write_text(json.dumps({"ideas": [{"a": "a0", "b": "b0", "hypothesis": "PLACEHOLDER"}] * 10}))
    assert mr.build_manifest()["llm_jobs"]["q1__G"]["status"] == "invalid"


# ---------------------------------------------------------------- P1-2: candidate lookup failures
def _c_job(units_to_result):
    idm = {f"I{i}": u for i, u in enumerate(units_to_result)}
    llm.write_job(mr.K_C, "main_C_0000", "c prompt", {"id_map": idm})
    out = {"results": [dict(item_id=i, **units_to_result[u]) for i, u in idm.items()]}
    p = llm.out_path(mr.K_C, "main_C_0000")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out))


def test_c_lookup_failure_is_retryable_and_recovers(env, monkeypatch):
    u1, u2, u3, u4 = "a || b::post2019", "c || d::post2019", "e || f::post2019", "g || h::post2019"
    _c_job({u1: {"candidates": ["W1"]}, u2: {"candidates": ["W2", "W3"]}, u3: {"candidates": []},
            u4: {"candidates": [], "error": "rate limited"}})
    fail = {"W1", "W3"}

    def lookup(wid):
        if wid in fail:
            raise TimeoutError("timeout")
        return {"id": wid, "year": 2021, "title": "t", "abstract": "x"}
    monkeypatch.setattr(mr, "_lookup", lookup)
    store, _ = mr.c_candidates({})
    assert store[f"C::{u1}"]["status"] == "lookup_error" and store[f"C::{u1}"]["failed_ids"] == ["W1"]
    assert store[f"C::{u2}"]["status"] == "lookup_error" and [p["id"] for p in store[f"C::{u2}"]["resolved"]] == ["W2"]
    assert store[f"C::{u3}"] == {**store[f"C::{u3}"], "status": "ok", "papers": []}  # genuine empty list
    assert store[f"C::{u4}"]["status"] == "error"  # explicit searcher error, never an empty miss
    assert mr.primary_state({"A": "no_match", "C": "pending"})[0] == "pending"
    fail.clear()
    store, _ = mr.c_candidates(store)
    assert store[f"C::{u1}"]["status"] == "ok" and [p["id"] for p in store[f"C::{u1}"]["papers"]] == ["W1"]
    assert [p["id"] for p in store[f"C::{u2}"]["papers"]] == ["W2", "W3"]


def test_c_lookup_failures_exhaust_to_error(env, monkeypatch):
    u = "a || b::post2019"
    _c_job({u: {"candidates": ["W1"]}})
    monkeypatch.setattr(mr, "_lookup", lambda wid: (_ for _ in ()).throw(TimeoutError("x")))
    store = {}
    for _ in range(mr.MAX_ATTEMPTS):
        store, _ = mr.c_candidates(store, count_rounds=True)  # the `jobs` command counts rounds
    assert store[f"C::{u}"]["status"] == "error"


def test_read_only_calls_do_not_exhaust_lookup_retries(env, monkeypatch):
    u = "a || b::post2019"
    _c_job({u: {"candidates": ["W1"]}})
    monkeypatch.setattr(mr, "_lookup", lambda wid: (_ for _ in ()).throw(TimeoutError("x")))
    store = {}
    for _ in range(mr.MAX_ATTEMPTS * 3):  # repeated `status` calls
        store, _ = mr.c_candidates(store)
    assert store[f"C::{u}"]["status"] == "lookup_error"


def test_missing_candidates_key_is_an_error_not_a_miss(env, monkeypatch):
    u = "a || b::post2019"
    _c_job({u: {"queries": ["q"]}})
    monkeypatch.setattr(mr, "_lookup", lambda wid: {"id": wid, "year": 2021})
    store, _ = mr.c_candidates({})
    assert store[f"C::{u}"]["status"] == "error"


# ---------------------------------------------------------------- P1-3: retries for J0 / C / J1
def _answer(kind, job, text):
    p = llm.out_path(kind, job)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def test_invalid_j0_output_is_retried_and_valid_retry_wins(env, monkeypatch):
    pk = "a || b"
    monkeypatch.setattr(mr, "pairs", lambda: [pk])
    paper = {"id": "W1", "year": 2010, "title": "a affects b", "abstract": "x"}
    json.dump({f"A::{pk}::pre2020": {"status": "ok", "papers": [paper]},
               f"A::{pk}::post2019": {"status": "ok", "papers": []}}, open(mr.STORE, "w"))
    mr.jobs()
    _answer(mr.K_J0A, "main_J0_A_0000", "not json")
    F, _ = mr.facts()
    assert F[f"{pk}::pre2020"]["A"] == "pending"  # invalid output: retry, not a miss
    assert mr.jobs()[mr.K_J0A] == 1  # a fresh attempt is queued
    idm = llm.read_meta(mr.K_J0A, "main_J0_A_0001")["id_map"]
    iid = next(iter(idm))
    _answer(mr.K_J0A, "main_J0_A_0001", json.dumps({"judgments": [
        {"item_id": iid, "window": "pre2020", "match": True, "paper_id": "W1"}]}))
    F, _ = mr.facts()
    assert F[f"{pk}::pre2020"]["A"] == "match"  # the valid retry settles the unit despite the earlier invalid one


def test_repeated_invalid_outputs_exhaust_and_are_surfaced(env, monkeypatch):
    pk = "a || b"
    monkeypatch.setattr(mr, "pairs", lambda: [pk])
    paper = {"id": "W1", "year": 2010, "title": "t", "abstract": "x"}
    json.dump({f"A::{pk}::pre2020": {"status": "ok", "papers": [paper]},
               f"A::{pk}::post2019": {"status": "ok", "papers": []}}, open(mr.STORE, "w"))
    for i in range(mr.MAX_ATTEMPTS):
        mr.jobs()
        _answer(mr.K_J0A, f"main_J0_A_{i:04d}", "not json")
    made = mr.jobs()
    assert made[mr.K_J0A] == 0 and made["exhausted"] >= 1
    F, _ = mr.facts()
    assert F[f"{pk}::pre2020"]["A"] == "error"  # exhausted: an error, never a miss


def test_decisive_c_error_is_requeued(env, monkeypatch):
    pk = "a || b"
    monkeypatch.setattr(mr, "pairs", lambda: [pk])
    json.dump({f"A::{pk}::pre2020": {"status": "ok", "papers": []},
               f"A::{pk}::post2019": {"status": "ok", "papers": []}}, open(mr.STORE, "w"))
    assert mr.jobs()[mr.K_C] == 1  # both windows are A misses: post-2019 C first
    idm = llm.read_meta(mr.K_C, "main_C_0000")["id_map"]
    _answer(mr.K_C, "main_C_0000", json.dumps({"results": [{"item_id": i, "candidates": [], "error": "rate limited"}
                                                            for i in idm]}))
    assert mr.jobs()[mr.K_C] == 1  # the error is retried with a new attempt
    assert '"error"' in json.loads((llm.JOBS / mr.K_C / "main_C_0000.json").read_text())["prompt"]  # v2 contract


# ---------------------------------------------------------------- P1-4: unmappable and empty slots
def test_unmapped_r_uses_raw_names_primary_and_is_nonhit_in_sensitivity(env, monkeypatch):
    rows = [{"qid": "q1", "method": "R", "rank": 1, "a": None, "b": "y", "a_raw": "foo", "b_raw": "y"},
            {"qid": "q1", "method": "R", "rank": 2, "a": None, "b": None, "a_raw": None, "b_raw": None}]
    with (env / "ideas_main.jsonl").open("w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    monkeypatch.setattr(mr, "facts", lambda: ({"foo || y::pre2020": {"A": "no_match", "C": "no_match"},
                                               "foo || y::post2019": {"A": "match", "A_paper": "W1",
                                                                      "J1": {"match": True, "quote_ok": True,
                                                                             "paper_id": "W1"}}}, {}))
    monkeypatch.setattr(mr, "require_complete_generation", lambda: {})
    mr.label()
    prim = [json.loads(l) for l in open(env / "labelled_main.jsonl")]
    sens = [json.loads(l) for l in open(env / "labelled_main_U.jsonl")]
    assert prim[0]["pair_key"] == "foo || y" and prim[0]["hit"] is True and prim[0]["unmapped"] is True
    assert sens[0]["hit"] is False  # sensitivity rule: unmappable concept -> non-hit
    assert prim[1]["hit"] is False and prim[1]["measure_status"] == "no_pair"  # genuinely empty slot
