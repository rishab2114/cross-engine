"""Queue the atom-extraction jobs (10 papers per job) through the repository's job machinery."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from discovery import llm  # noqa: E402
from discovery.budget import est_tokens  # noqa: E402

KIND, PER = "atoms_pilot", 10
papers = json.loads((Path(__file__).parent / "papers.json").read_text())


def render(batch):
    return "\n\n".join(f"- id: {p['id']}\n  title: {p['title']}\n  abstract: {p['abstract']}" for p in batch)


n = 0
for i in range(0, len(papers), PER):
    batch = papers[i:i + PER]
    prompt = llm.template("atoms_extract.md").format(items=render(batch))
    assert est_tokens(prompt) < 30000, est_tokens(prompt)
    llm.write_job(KIND, f"{KIND}_{n:04d}", prompt, {"ids": [p["id"] for p in batch]})
    n += 1
print(n, "jobs queued")
