import json
import sys
from collections import Counter
from pathlib import Path

import automatic
import scoped

ROOT = Path(__file__).parent


def evaluate(folder):
    labels = json.loads((ROOT / "audit_labels.json").read_text())
    first = json.loads((ROOT / "anchors.json").read_text())
    extra = json.loads((ROOT / "extra.json").read_text())
    results = {}
    excerpt_index = 0
    for paper, targets in {**first, **extra}.items():
        pdf = folder / (paper + ".pdf")
        raw = automatic.read(pdf)
        item = {"pdf_sha256": automatic.sha256(pdf.read_bytes()).hexdigest()}
        for name, module in [("frozen", automatic), ("revised", scoped)]:
            if name == "frozen" and paper in extra:
                continue
            rows = module.extract(raw)
            output = {
                "sentences": len(rows),
                "targets": [],
                "roles": dict(Counter(t for x in rows for t in x["tags"])),
            }
            for tag, term, desc in targets:
                found = [r for r in rows if term in r["text"] and tag in r["tags"]]
                refs = []
                for r in found:
                    refs.append(
                        {k: v for k, v in r.items() if k not in ("text", "section")}
                    )
                output["targets"].append(
                    {"term": term, "description": desc, "found": refs}
                )
            if name == "frozen":
                sample = []
                count = Counter()
                for row in rows:
                    tags = [t for t in row["tags"] if count[t] < 2]
                    count.update(row["tags"])
                    if tags:
                        if labels[str(excerpt_index)]["sha"] != row["sha"]:
                            raise ValueError("Review source mismatch")
                        sample.append(
                            {
                                "index": excerpt_index,
                                "sha": row["sha"],
                                "page": row["page"],
                                "tags": tags,
                                "supported": labels[str(excerpt_index)]["supported"],
                            }
                        )
                    excerpt_index += 1
                output["review"] = sample
            item[name] = output
        results[paper] = item
    return results


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])), indent=2))
