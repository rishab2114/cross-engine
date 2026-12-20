"""Compact reproducibility receipts without redistributing source text."""

import json
from collections import Counter
from pathlib import Path

from assembly import save, sha


def summary(path):
    data = json.loads(path.read_text())
    items = data["frames"]
    return dict(
        hash=sha(path),
        alien_source=data["idea_source"],
        released=data["concepts"],
        documents=data["docs"],
        links=len(items),
        routed=data["proposals"],
        roles=Counter(f["role"] for f in items if "proposal" in f),
        complete=len(data["assembled"]),
        complete_with_relation=sum(bool(x["models"]) for x in data["assembled"]),
    )


if __name__ == "__main__":
    save(
        Path("local_routes.json"),
        {x: summary(Path(x + ".json")) for x in ("pilot", "full_frames")},
    )
