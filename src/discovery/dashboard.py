"""Local topic dashboard for the existing Cross Engine prototype.

Run: python -m discovery.dashboard
Requires the trusted locally built data/engine.pkl. No external API calls,
no automatic paid LLM calls, no modification of registered study outputs.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import secrets
import time
import traceback
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import study
from .engine import Engine, STATE
from .methods import candidates

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "data" / "dashboard_runs"
METHODS = {"G": "Graph paths", "P": "Pairwise", "R": "Retrieval brainstorm",
           "RN": "Retrieval + novelty rule", "B": "Popularity baseline"}


def escaped(value):
    return html.escape(str(value), quote=True)


def run_topic(engine, topic, method, index_hash, run_root=RUNS):
    """Run real local retrieval and candidate selection; persist an isolated receipt."""
    topic = topic.strip()
    if not topic or len(topic) > 2000 or method not in METHODS:
        raise ValueError("Enter a topic or question (1–2000 characters) and valid method.")
    run_root = Path(run_root)
    run_root.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + secrets.token_hex(6)
    directory = run_root / run_id
    directory.mkdir()
    result = {"run_id": run_id, "topic": topic, "method": method,
              "engine_sha256": index_hash, "papers_in_index": len(engine.docs),
              "status": "running", "started_at": datetime.now(timezone.utc).isoformat(),
              "scope": "Local indexed corpus only; no external acquisition or verified discovery."}
    start = time.monotonic()

    def save():
        tmp = directory / "receipt.tmp"
        tmp.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(directory / "receipt.json")

    save()
    try:
        study._engine = engine
        query = {"qid": run_id, "text": topic, "field": None}
        retrieved = engine.retriever.search(topic, k=20)
        result["retrieved"] = [{k: p.get(k) for k in ("id", "title", "year", "field")} for p in retrieved]
        result["concepts"] = [{"topic": c, "score": float(s)} for c, s in engine.top_concepts(topic, 20)]
        if method == "B":
            result["candidates"] = candidates.popularity(engine, topic)
            result["status"] = "baseline_complete"
        else:
            prompt, meta = study.build_generation_job(method, query)
            result["candidates"] = meta.get("candidates", [])
            result["generation_evidence_ids"] = meta.get("evidence_ids", [])
            # Deliberately export rather than call a paid provider or touch frozen jobs.
            (directory / "generation_job.json").write_text(
                json.dumps({"prompt": prompt, "meta": meta}, indent=2, ensure_ascii=False),
                encoding="utf-8")
            result["status"] = "awaiting_llm_generation"
        ids = dict.fromkeys([pid for c in result["candidates"] for pid in c.get("evidence_ids", [])]
                            + result.get("generation_evidence_ids", []))
        result["evidence"] = {pid: {k: engine.by_id[pid].get(k) for k in ("id", "title", "year", "field")}
                              for pid in ids if pid in engine.by_id}
    except Exception:
        result["status"] = "failed"
        result["error"] = "Local engine stage failed. Inspect the server terminal."
        traceback.print_exc()
    finally:
        result["elapsed_seconds"] = round(time.monotonic() - start, 3)
        save()
    return result


def page(body):
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cross Engine | Research workspace</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#172735;font:16px/1.6 system-ui,sans-serif}
main{max-width:1000px;margin:40px auto;padding:0 20px}header{margin-bottom:24px}
h1{font-size:32px;letter-spacing:-1px;margin:0}h2{font-size:20px;margin:0 0 12px}
p{margin:8px 0}section{background:white;border:1px solid #dce3e8;border-radius:12px;padding:22px;margin:16px 0}
label{font-weight:600;display:block;margin:12px 0 6px}textarea,select{font:inherit;width:100%;padding:12px;border:1px solid #9baab4;border-radius:8px;background:white}
button{margin-top:16px;padding:12px 22px;border:0;border-radius:8px;background:#154f55;color:white;font:inherit;font-weight:600;cursor:pointer}
small,.muted{color:#556873}a{color:#12575e}li{margin:8px 0}article{border-top:1px solid #dce3e8;padding:12px 0}
code{overflow-wrap:anywhere}.tag{font-size:12px;font-weight:700;color:#154f55;text-transform:uppercase;letter-spacing:1px}
</style><main>""" + body + "</main></html>"


def render_home(engine, csrf, index_hash, run_root):
    options = "".join(f'<option value="{k}">{escaped(v)}</option>' for k, v in METHODS.items())
    past = []
    for f in sorted(run_root.glob("*/receipt.json"), reverse=True)[:20]:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
            past.append(f'<li><a href="/run/{escaped(r["run_id"])}">{escaped(r["topic"])}</a> — {escaped(r["status"])}</li>')
        except (OSError, ValueError, KeyError):
            continue
    fields = ", ".join(sorted({str(p.get("field", "unknown")) for p in engine.docs}))
    return page(f"""<header><div class="tag">Research workspace / prototype</div><h1>Cross Engine</h1>
<p class="muted">{len(engine.docs):,} indexed papers · {escaped(fields)} · index {escaped(index_hash[:12])}</p></header>
<section><h2>Start research</h2><p>Enter a subject, topic or research question. No new code is needed for each request.</p>
<form method="post" action="/start"><input type="hidden" name="csrf" value="{csrf}">
<label for="topic">Research topic</label><textarea id="topic" name="topic" rows="4" maxlength="2000" required placeholder="e.g. Cascading failures in financial networks"></textarea>
<label for="method">Research method</label><select id="method" name="method">{options}</select>
<button type="submit">Start research</button></form>
<p><small>Runs local retrieval and the selected existing method. Graph and retrieval LLM methods prepare a generation job; they do not automatically call a provider. No live literature acquisition, validated novelty or Phase 2 atom discovery yet.</small></p></section>
<section><h2>Research history</h2><ul>{''.join(past) or '<li>No runs yet.</li>'}</ul></section>""")


def render_result(r):
    parts = [f'<header><a href="/">← Research workspace</a><h1>{escaped(r["topic"])}</h1>'
             f'<p class="tag">{escaped(r["status"])}</p><p>{escaped(METHODS.get(r["method"], r["method"]))} · '
             f'{escaped(r.get("elapsed_seconds", "pending"))} seconds · {escaped(r["papers_in_index"])} papers in index</p></header>',
             f'<section><p>{escaped(r["scope"])}</p>']
    if r.get("error"):
        parts.append(f'<p>{escaped(r["error"])}</p>')
    if r["status"] == "awaiting_llm_generation":
        parts.append('<p>Retrieval and selection are complete. LLM generation is pending; these are associations, not verified hypotheses.</p>')
    parts.append(f'<p><a href="/run/{escaped(r["run_id"])}/receipt">Download JSON receipt</a></p>')
    if r["status"] == "awaiting_llm_generation":
        parts.append(f'<p><a href="/run/{escaped(r["run_id"])}/job">Download generation job</a></p>')
    parts.append('</section><section><h2>Candidate concept pairs</h2>')
    for c in r.get("candidates", []):
        parts.append(f'<article><strong>{escaped(c.get("a", ""))} ↔ {escaped(c.get("b", ""))}</strong>')
        parts.append(f'<p>Method score: {escaped(c.get("score", ""))} (not a probability)</p>')
        for path in c.get("paths", []):
            parts.append(f'<p>Association path: {escaped(" → ".join(path))}</p>')
        for pid in c.get("evidence_ids", []):
            d = r.get("evidence", {}).get(pid, {})
            parts.append(f'<p>{escaped(d.get("title", pid))} · {escaped(d.get("year", ""))} · <code>{escaped(pid)}</code></p>')
        parts.append('</article>')
    if not r.get("candidates"):
        parts.append('<p>No pair shortlist produced by this method/run.</p>')
    parts.append('</section><section><h2>Related literature in the local index</h2>')
    for p in r.get("retrieved", []):
        parts.append(f'<article><strong>{escaped(p["title"])}</strong><p class="muted">{escaped(p["year"])} · {escaped(p["field"])} · <code>{escaped(p["id"])}</code></p></article>')
    parts.append('</section><section><h2>Related keywords</h2><p>')
    parts.append(escaped(", ".join(c["topic"] for c in r.get("concepts", []))))
    parts.append('</p></section>')
    return page("".join(parts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not STATE.is_file():
        parser.error("No trusted local engine cache. Build the engine from an authorised corpus first; see README.")
    with STATE.open("rb") as f:
        index_hash = hashlib.file_digest(f, "sha256").hexdigest()
    engine = Engine.load()
    RUNS.mkdir(parents=True, exist_ok=True)
    csrf = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def send_bytes(self, status, body, kind="text/html; charset=utf-8", filename=None):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(body)

        def send_page(self, status, body):
            self.send_bytes(status, body.encode("utf-8"))

        def valid_host(self):
            return self.headers.get("Host") in {f"127.0.0.1:{args.port}", f"localhost:{args.port}"}

        def do_GET(self):
            if not self.valid_host():
                return self.send_error(403)
            path = urlsplit(self.path).path
            if path == "/":
                return self.send_page(200, render_home(engine, csrf, index_hash, RUNS))
            tokens = path.strip("/").split("/")
            if len(tokens) in (2, 3) and tokens[0] == "run" and tokens[1].replace("-", "").isalnum():
                directory = RUNS / tokens[1]
                if len(tokens) == 3 and tokens[2] in {"receipt", "job"}:
                    name = "receipt.json" if tokens[2] == "receipt" else "generation_job.json"
                    f = directory / name
                    if f.is_file():
                        return self.send_bytes(200, f.read_bytes(), "application/json", name)
                elif len(tokens) == 2 and (directory / "receipt.json").is_file():
                    r = json.loads((directory / "receipt.json").read_text(encoding="utf-8"))
                    return self.send_page(200, render_result(r))
            self.send_error(404)

        def do_POST(self):
            if not self.valid_host() or self.path != "/start":
                return self.send_error(403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 16000:
                    raise ValueError()
                form = parse_qs(self.rfile.read(size).decode("utf-8"), max_num_fields=4)
                if not secrets.compare_digest(form.get("csrf", [""])[0], csrf):
                    return self.send_error(403)
                result = run_topic(engine, form.get("topic", [""])[0], form.get("method", [""])[0], index_hash)
            except (ValueError, UnicodeError):
                return self.send_page(400, page('<p>Invalid topic or method. <a href="/">Return</a></p>'))
            self.send_response(303)
            self.send_header("Location", "/run/" + result["run_id"])
            self.end_headers()

    # Single-worker, loopback-only: avoids shared study._engine races and public exposure.
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Cross Engine: http://127.0.0.1:{args.port} (local only)")
        server.serve_forever()


if __name__ == "__main__":
    main()
