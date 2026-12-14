"""Use unmodified Cross Engine operators. Save all text locally, publish IDs and short derived phrases."""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "idea_lab"))
from checks import reopen
from engine import Discovery

folder = Path(sys.argv[1])
data = [json.loads((folder / f"q{i}.json").read_text()) for i in range(2)]
docs = [p for batch in data for p in batch["docs"]]
report = {
    "sources": [
        {
            "id": p["id"],
            "title": p["title"],
            "url": p["url"],
            "sha256": hashlib.sha256(p["abstract"].encode()).hexdigest(),
        }
        for p in docs
    ]
}
for i, batch in enumerate(data):
    q = batch["query"]
    d = Discovery(docs, q)
    rows = [d.proposal(p) for p in d.generate()]
    raw = {"atoms": d.a, "proposals": {"typed": rows}}
    checks = reopen(raw)
    (folder / f"private{i}.json").write_text(json.dumps({"raw": raw, "checks": checks}))
    report[str(i)] = {
        "question": q,
        "works": len(d.docs),
        "atoms": len(d.a),
        "paths": len(rows),
        "checks": len(checks),
        "top": rows[:5],
        "reopened": [r["atoms"] for r in checks[:5]],
    }
print(json.dumps(report, indent=2))
