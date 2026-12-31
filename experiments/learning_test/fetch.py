"""Download id, year and keywords for all papers in both fields (raw data is gitignored)."""
import gzip, hashlib, json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
H = Path(__file__).parent; ROOT = H.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from discovery import corpus, openalex as oa
RAW = ROOT / "data" / "raw" / "learning_test"
LOCK = threading.Lock()


def note_remaining(r):
    """OpenAlex's free day resets at 04:00 UTC, not midnight, so the cost log alone can miss spending from the same
    billing day. Its own remaining balance feeds check_budget, which stops at $0.90 of the $1 allowance."""
    try:
        oa._last_remaining_usd = float(r.headers["X-RateLimit-Remaining-USD"]); oa._last_remaining_day = oa._utc_day()
    except (KeyError, ValueError):
        pass


def call(params):
    for i in range(7):
        with LOCK:
            oa.check_budget()
        try:
            r = requests.get(oa.BASE + "/works", params=params, timeout=90)
        except requests.RequestException:
            time.sleep(2 ** i); continue
        if r.status_code == 200:
            with LOCK:
                oa._log_cost("works", params, r.headers.get("X-RateLimit-Cost-USD"))
                note_remaining(r)
            return r.json()
        if r.status_code == 429 and ("daily_budget" in r.text or "Insufficient budget" in r.text):
            raise oa.BudgetExceeded(f"OpenAlex free allowance used up; resets in {r.headers.get('Retry-After')} s")
        if r.status_code not in (429, 500, 502, 503, 504):
            raise RuntimeError(f"{r.status_code} {r.text[:200]}")
        time.sleep(2 ** i)
    raise RuntimeError("retries exhausted")


def one(field, year):
    out = RAW / f"{field}_{year}.tsv.gz"
    if out.exists():
        return field, year, sum(1 for _ in gzip.open(out))
    rows, cur, want = {}, "*", None
    while cur:
        d = call({"filter": f"{corpus.FIELDS[field]},publication_year:{year},{corpus.BASE_FILTER}", "per_page": 200,
                  "cursor": cur, "select": "id,keywords"})
        want = want or d["meta"]["count"]
        for w in d["results"]:
            ks = sorted({k["id"].rsplit("/", 1)[-1] + "\x1f" + k["display_name"].lower() for k in w["keywords"] or []})
            rows[w["id"].rsplit("/", 1)[-1]] = "\x1e".join(ks)
        cur = d["meta"].get("next_cursor") if d["results"] else None
    if len(rows) < 0.99 * want:
        raise RuntimeError(f"{field} {year}: got {len(rows)} of {want}")
    tmp = out.with_suffix(".tmp")
    with gzip.open(tmp, "wt") as fh:
        fh.writelines(f"{k}\t{year}\t{v}\n" for k, v in sorted(rows.items()))
    tmp.rename(out)
    return field, year, len(rows)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    jobs = [(f, y) for f in corpus.FIELDS for y in range(2000, 2020)]
    with ThreadPoolExecutor(10) as ex:
        res = list(ex.map(lambda j: one(*j), jobs))
    man = {f"{f}:{y}": {"papers": n, "sha256": hashlib.sha256(gzip.open(RAW / f"{f}_{y}.tsv.gz").read()).hexdigest()} for f, y, n in res}
    (H / "data_manifest.json").write_text(json.dumps({"fetched": time.strftime("%Y-%m-%d", time.gmtime()), "total": sum(n for *_, n in res), "files": man}, indent=1))
    print("papers", sum(n for *_, n in res), "spent today", round(oa.spent_today_usd(), 3))


if __name__ == "__main__":
    main()
