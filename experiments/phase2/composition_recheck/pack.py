"""Post-hoc complete quote packing. Same five sources, headings and label format."""

import itertools
import json
import sys
from pathlib import Path


def pack(papers, atoms, budget):
    options = []
    for n, p in enumerate(papers, 1):
        group = atoms.get(p["id"], [])
        if len(group) > 3:
            raise ValueError("expected at most three atoms per paper")
        if any(a["span"] not in p["abstract"] for a in group):
            raise ValueError("non-verbatim span")
        head = f"[{n}] {p['title'][:90]} ({p['year']}): "
        choices = []
        for count in range(len(group) + 1):
            for subset in itertools.combinations(range(len(group)), count):
                chosen = [group[j] for j in subset]
                body = "; ".join(
                    f"""{a["type"]}: {a["label"]} ("{a["span"]}")""" for a in chosen
                )
                line = head + (
                    body or ("(omitted for space)" if group else "(no atoms extracted)")
                )
                choices.append((line, subset, len(set(a["type"] for a in chosen))))
        options.append(choices)
    best = None
    for packet in itertools.product(*options):
        size = sum(len(line) for line, _, _ in packet) + len(packet) - 1
        if size > budget:
            continue
        merit = (
            sum(bool(s) for _, s, _ in packet),
            sum(k for _, _, k in packet),
            sum(len(s) for _, s, _ in packet),
            -size,
        )
        if best is None or merit > best[0]:
            best = (merit, packet)
    if best is None:
        raise ValueError("headers exceed budget")
    return "\n".join(item[0] for item in best[1]), [item[1] for item in best[1]]


def run(root):
    base = root / "experiments/phase2/composition_2b"
    atoms = json.loads((base / "atoms_2b.json").read_text())
    papers = {
        p["id"]: p
        for q in json.loads((base / "design.json").read_text())["questions"]
        for p in q["papers"]
    }
    rows = []
    for d in json.loads((base / "gen_design.json").read_text()):
        if d["arm"] != "A" or d["variant"] != "base":
            continue
        ps = [papers[k] for k in d["source_ids"]]
        row = {"key": d["key"], "original_chars": len(d["evidence"])}
        for name, budget in [("matched", min(2500, len(d["evidence"]))), ("cap", 2500)]:
            text, ids = pack(ps, atoms, budget)
            assert len(text) <= budget and len(ids) == 5
            for paper, group in zip(ps, ids, strict=True):
                for i in group:
                    assert atoms[paper["id"]][i]["span"] in text
            row[name] = {
                "complete": sum(map(len, ids)),
                "represented": sum(map(bool, ids)),
                "chars": len(text),
                "selected": ids,
            }
        rows.append(row)
    print(
        json.dumps(
            {
                "summary": {
                    name: {
                        field: sum(r[name][field] for r in rows)
                        for field in ["complete", "represented", "chars"]
                    }
                    for name in ["matched", "cap"]
                },
                "rows": rows,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
