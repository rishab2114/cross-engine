"""Amendment 8 re-judge sample and the external (C searcher) OpenAlex spend ledger."""
import json

from discovery import main_run, openalex


def test_rejudge_sample_is_stable_and_about_ten_percent():
    units = [f"a{i} || b{i}::post2019" for i in range(5000)]
    sel = [u for u in units if main_run.in_rejudge_sample(u)]
    assert 0.08 < len(sel) / len(units) < 0.12
    # membership depends only on the unit, not on which other units exist
    assert sel == [u for u in units[::-1] if main_run.in_rejudge_sample(u)][::-1]


def test_kappa():
    assert main_run._kappa([]) is None
    assert main_run._kappa([(True, True), (False, False)]) == 1.0
    k = main_run._kappa([(True, True), (True, False), (False, False), (False, True)])
    assert abs(k) < 1e-12


def test_log_external_is_idempotent_and_counted(tmp_path, monkeypatch):
    log = tmp_path / "costs.jsonl"
    monkeypatch.setattr(openalex, "COST_LOG", log)
    import time
    assert openalex.log_external("main_C_out/x.json", 40, time.time())
    assert not openalex.log_external("main_C_out/x.json", 40, time.time())
    assert abs(openalex.spent_today_usd() - 0.04) < 1e-9
    rec = json.loads(log.read_text().splitlines()[0])
    assert rec["estimated"] and rec["external"] == 40
    # yesterday's searcher output does not count toward today
    openalex.log_external("main_C_out/y.json", 500, time.time() - 2 * 86400)
    assert abs(openalex.spent_today_usd() - 0.04) < 1e-9
