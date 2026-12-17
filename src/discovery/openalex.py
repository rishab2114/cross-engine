"""Minimal OpenAlex client: cursor/sample paging, on-disk cache, abstract reconstruction."""
from __future__ import annotations

import hashlib
import json
import math
import os
import time
from pathlib import Path

import requests

BASE = "https://api.openalex.org"
CACHE = Path(__file__).resolve().parents[2] / "data" / "cache"

WORK_SELECT = ",".join([
    "id", "title", "publication_year", "abstract_inverted_index", "concepts",
    "keywords", "primary_topic", "referenced_works", "doi",
])


def reconstruct_abstract(inv: dict | None) -> str:
    """Rebuild abstract text from OpenAlex's inverted index."""
    if not inv:
        return ""
    pos: dict[int, str] = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))


def _cache_path(url: str, params: dict) -> Path:
    key = hashlib.sha1((url + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    return CACHE / f"{key}.json"


COST_LOG = CACHE.parent / "openalex_costs.jsonl"
DAILY_CAP_USD = 0.90          # free mode: stay inside the $1/day free allowance
_last_remaining_usd: float | None = None
_last_remaining_day: str | None = None   # UTC date the reading belongs to; a new day discards it


class BudgetExceeded(RuntimeError):
    """Raised instead of making an OpenAlex request that could go past the free daily allowance."""


def spent_today_usd() -> float:
    """Cost logged since 00:00 UTC today (requests made through this module)."""
    if not COST_LOG.exists():
        return 0.0
    import datetime as _dt
    midnight = _dt.datetime.now(_dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    total = 0.0
    for line in COST_LOG.open():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("t", 0) >= midnight:
            total += float(rec.get("cost_usd", 0))
    return total


def _utc_day() -> str:
    import datetime as _dt
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d")


def check_budget() -> None:
    spent = spent_today_usd()
    if spent >= DAILY_CAP_USD:
        raise BudgetExceeded(f"OpenAlex daily cap reached: ${spent:.3f} logged today >= ${DAILY_CAP_USD:.2f}")
    if _last_remaining_usd is not None and _last_remaining_day == _utc_day() and _last_remaining_usd <= 1.0 - DAILY_CAP_USD:
        raise BudgetExceeded(f"OpenAlex account reports only ${_last_remaining_usd:.3f} left today")


# Published list prices, used only when the billing header is absent so the cap fails closed, never open.
ESTIMATED_COST_USD = {"search": 0.001, "list": 0.0001, "singleton": 0.0}


def _log_cost(path: str, params: dict, cost: str | None) -> None:
    """Append the billed cost of each uncached request (OpenAlex X-RateLimit-Cost-USD header).
    A missing or unparseable header is charged at the list price for that kind of request (it was logged as 0)."""
    try:
        COST_LOG.parent.mkdir(parents=True, exist_ok=True)
        kind = "search" if (any("search" in k for k in params) or "search" in str(params.get("filter", ""))) else (
            "singleton" if "/" in path.strip("/") else "list")
        try:
            billed = float(cost)
            if not math.isfinite(billed) or billed < 0:  # "nan"/"inf"/negative would disable the cap
                raise ValueError(cost)
        except (TypeError, ValueError):
            billed = ESTIMATED_COST_USD[kind]
            cost = None  # logged as estimated
        with COST_LOG.open("a") as fh:
            fh.write(json.dumps({"t": time.time(), "kind": kind, "cost_usd": billed,
                                 **({} if cost is not None else {"estimated": True})}) + "\n")
    except (OSError, ValueError, TypeError) as exc:
        raise BudgetExceeded("Cannot record OpenAlex cost. Stop and reconcile the ledger.") from exc


def _ends_with_newline(path: Path) -> bool:
    with path.open("rb") as fh:
        fh.seek(-1, 2)
        return fh.read(1) == b"\n"


def log_external(source: str, n_searches: int, t: float) -> bool:
    """Record searches made outside this module (e.g. C searcher subagents using curl or the MCP tools),
    charged at the list search price, so the daily cap sees them. Idempotent per `source`; returns True if logged."""
    if COST_LOG.exists():
        for line in COST_LOG.open():
            try:
                if json.loads(line).get("source") == source:
                    return False
            except ValueError:
                continue
    COST_LOG.parent.mkdir(parents=True, exist_ok=True)
    with COST_LOG.open("a") as fh:
        if COST_LOG.stat().st_size and not _ends_with_newline(COST_LOG):
            fh.write("\n")  # a truncated earlier line must not swallow this record
        fh.write(json.dumps({"t": t, "kind": "search", "cost_usd": round(n_searches * ESTIMATED_COST_USD["search"], 6),
                             "estimated": True, "external": n_searches, "source": source}) + "\n")
    return True


class OpenAlexHTTPError(RuntimeError):
    def __init__(self, status: int, body: str):
        super().__init__(f"OpenAlex HTTP {status}: {body}")
        self.status, self.body = status, body


def get(path: str, params: dict | None = None, use_cache: bool = True, retries: int = 5) -> dict:
    params = dict(params or {})
    url = f"{BASE}/{path.lstrip('/')}"
    cp = _cache_path(url, params)
    if use_cache and cp.exists():
        try:
            return json.loads(cp.read_text())
        except ValueError:
            pass  # truncated cache file: refetch rather than failing this key forever
    delay = 1.0
    for attempt in range(retries):
        check_budget()
        try:
            r = requests.get(url, params=params, timeout=60)
            global _last_remaining_usd, _last_remaining_day
            try:
                rem = float(r.headers.get("X-RateLimit-Remaining-USD"))
                if math.isfinite(rem):
                    _last_remaining_usd, _last_remaining_day = rem, _utc_day()
            except (TypeError, ValueError):
                pass
            if r.status_code == 200:
                data = r.json()
                CACHE.mkdir(parents=True, exist_ok=True)
                tmp = cp.with_name(f".{cp.name}.tmp{os.getpid()}")
                tmp.write_text(json.dumps(data))
                os.replace(tmp, cp)  # atomic; keep the paid response even if the ledger write then fails
                _log_cost(path, params, r.headers.get("X-RateLimit-Cost-USD"))
                return data
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(delay)
                delay *= 2
                continue
            # any other status is permanent: fail now with the status and body, no retries (code review #7)
            raise OpenAlexHTTPError(r.status_code, (getattr(r, "text", "") or "")[:300])
        except requests.RequestException:
            if attempt == retries - 1:
                raise RuntimeError("OpenAlex transport failure") from None
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("OpenAlex retries exhausted")


def sample_works(filter_str: str, n: int, seed: int, select: str = WORK_SELECT) -> list[dict]:
    """Fixed-seed random sample of up to n works matching filter (no ranking by citations)."""
    out: list[dict] = []
    seen_ids: set = set()
    page = 1
    while len(out) < n:
        data = get("works", {
            "filter": filter_str, "sample": n, "seed": seed,
            "per_page": 200, "page": page, "select": select,
        })
        res = data.get("results", [])
        if not res:
            break
        new = [w for w in res if w["id"] not in seen_ids]
        if not new:
            break  # a page of only repeats: stop instead of looping
        seen_ids.update(w["id"] for w in new)
        out.extend(new)
        page += 1
    # de-duplicate (OpenAlex sampling can repeat across pages)
    seen, uniq = set(), []
    for w in out:
        if w["id"] not in seen:
            seen.add(w["id"])
            uniq.append(w)
    return uniq[:n]


def count_works(filter_str: str, search: str | None = None) -> int:
    params = {"filter": filter_str, "per_page": 1, "select": "id"}
    if search:
        params["search"] = search
    return get("works", params)["meta"]["count"]


def search_works(filter_str: str, search: str, per_page: int = 5,
                 select: str = "id,title,publication_year,abstract_inverted_index,doi") -> list[dict]:
    data = get("works", {"filter": filter_str, "search": search, "per_page": per_page, "select": select})
    return data.get("results", [])
