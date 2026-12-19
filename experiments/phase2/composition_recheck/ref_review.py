"""Resolve visible pointers only. No semantic credit for choosing a valid pointer."""

import json
import random
import sys
from collections import Counter
from pathlib import Path

from atom_refs import FIELDS, digest, jobs, read


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate field")
    return dict(pairs)


def resolve(job, text):
    try:
        p = json.loads(text, object_pairs_hook=unique)
    except (ValueError, TypeError):
        return dict(state="invalid_json")
    if not isinstance(p, dict):
        return dict(state="invalid_shape")
    if set(p) == {"abstain"} and isinstance(p["abstain"], str) and p["abstain"].strip():
        return dict(state="abstained")
    if (
        set(p) != set(FIELDS) | {"donor", "target"}
        or not all(isinstance(x, str) and x.strip() for x in p.values())
        or p.get("direction") not in ("increase", "decrease")
    ):
        return dict(state="incomplete")
    refs = [job["refs"].get(p[r]) for r in ("donor", "target")]
    if None in refs:
        return dict(state="unavailable_pointer")
    return dict(
        state="distinct" if refs[0]["work"] != refs[1]["work"] else "same_work",
        donor=refs[0],
        target=refs[1],
        proposal=p,
    )


def evaluate(responses):
    design = {j["id"]: j for j in jobs()}
    rows = {}
    for r in responses:
        job = design[r["id"]]
        key = job["key"]
        if key in rows:
            raise ValueError("duplicate response")
        rows[key] = dict(
            **resolve(job, r["answer"]),
            stop=r["stop"],
            model_sha256=r["model_sha256"],
            response_hash=digest(r["answer"]),
            request_id=r["id"],
        )
    triples = []
    for key, row in rows.items():
        if not key.endswith("|base"):
            continue
        trio = [rows.get(key[:-4] + v, {}) for v in ("base", "repeat", "swap")]
        if not all("donor" in a for a in trio):
            continue
        if len(set(a["model_sha256"] for a in trio)) != 1:
            raise ValueError("mixed models")
        pair = lambda x: [x[t]["uid"] for t in ("donor", "target")]
        triples.append(
            dict(
                base=key,
                repeat_pair_same=pair(row) == pair(trio[1]),
                swap_pair_same=pair(row) == pair(trio[2]),
                base_used_replaced_work=any(
                    row["proposal"][k].startswith("A") for k in ("donor", "target")
                ),
            )
        )
    return dict(
        expected=len(design),
        received=len(rows),
        states=Counter(r["state"] for r in rows.values()),
        triples=triples,
        rows=rows,
    )


def export(folder, out):
    responses = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]
    report = evaluate(responses)
    papers = {p["id"]: p for q in read("design")["questions"] for p in q["papers"]}
    raw = {r["id"]: r["answer"] for r in responses}
    sheets = []
    for r in report["rows"].values():
        entry = dict(
            code=digest("review/" + r["request_id"]),
            answer=raw[r["request_id"]],
            sources={},
            ratings=dict.fromkeys(
                [
                    "donor_output_supported",
                    "target_input_supported",
                    "bridge_plausible",
                    "test_falsifiable",
                    "counterevidence",
                    "notes",
                ]
            ),
        )
        for role in ("donor", "target"):
            if role in r:
                a = r[role]
                p = papers[a["work"]]
                entry["sources"][role] = dict(
                    title=p["title"], abstract=p["abstract"], quote=a["span"]
                )
        sheets.append(entry)
    random.Random(62019).shuffle(sheets)
    out.mkdir(parents=True, exist_ok=False)
    (out / "review.json").write_text(json.dumps(sheets, indent=2))
    (out / "private.json").write_text(json.dumps(report, indent=2))
    # Preserve exact answer bytes for offline replay alongside the private report.
    (out / "responses.json").write_text(json.dumps(responses, indent=2))


if __name__ == "__main__":
    export(*map(Path, sys.argv[1:]))
