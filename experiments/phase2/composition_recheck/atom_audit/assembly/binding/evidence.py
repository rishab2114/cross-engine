"""Audit directional support separately from lexical retrieval and transfer outcomes."""

import json
import sys
from pathlib import Path

from assembly import save, sha
from integrate import keys, sha_text


def rank(row):
    # No reference labels in ranking. Keep the evidence components separate.
    return (-row["agreement"], -row["typed"], -row["coverage"], row["id"])


def audit(src, corpus, ideas, out):
    source = json.loads(src.read_text())
    if source["idea_source"] != sha(ideas):
        raise ValueError("idea version")
    donors = json.loads(ideas.read_text())["atom_assignments"]
    docs = {d["doc_key"]: d for d in map(json.loads, corpus.open())}
    rows = []
    gold = {}
    for i, f in enumerate(source["frames"]):
        d = docs[f["work"]]
        w = sum(d["sentences"], [])
        (a, b), (c, e) = f["spans"]
        if (
            sha_text(w) != f["version"]
            or " ".join(w[a:b]) != f["resource"]
            or " ".join(w[c:e]) != f["purpose"]
        ):
            raise ValueError("source mismatch")
        if not 0 <= a < b <= len(w) or not 0 <= c < e <= len(w):
            raise ValueError("span")
        labels = {
            tuple(r[:4]) for sent in d["relations"] for r in sent if r[4] == "USED-FOR"
        }
        gold[i] = ((a, b - 1, c, e - 1) in labels, (c, e - 1, a, b - 1) in labels)
        row = dict(
            id=i,
            work=f["work"],
            spans=f["spans"],
            agreement=len(set(f["models"])),
            typed=int(f["role"] == "Method"),
            transfer="unverified",
        )
        donor = f.get("alien")
        if donor:
            idea = donors[donor["id"]]
            if (
                donor["hash"] != sha_text(idea["text"])
                or donor["work"] != idea["paper_id"]
            ):
                raise ValueError("donor mismatch")
            terms = keys(idea["text"])
            s = keys(f["resource"])
            t = keys(f["purpose"])
            row.update(
                donor=donor["id"],
                coverage=len(terms & (s | t)) / max(1, len(terms)) ** 0.5,
                resource_overlap=len(terms & s),
                purpose_overlap=len(terms & t),
            )
        rows.append(row)

    def count(items):
        return dict(
            n=len(items),
            supported=sum(gold[r["id"]][0] for r in items),
            reverse_supported=sum(gold[r["id"]][1] for r in items),
        )

    routed = [r for r in rows if "donor" in r]
    lexical = sorted(routed, key=lambda r: (-r["coverage"], r["id"]))
    reviewed = sorted(routed, key=rank)
    report = dict(
        all=count(rows),
        routed=count(routed),
        unrouted=count([r for r in rows if "donor" not in r]),
        rankings={
            name: {str(k): count(order[:k]) for k in (25, 50, 100, 200)}
            for name, order in [
                ("lexical", lexical),
                ("agreement_type_lexical", reviewed),
            ]
        },
        method=count([r for r in routed if r["typed"]]),
        both_endpoints=count(
            [r for r in routed if r["resource_overlap"] and r["purpose_overlap"]]
        ),
        source=sha(src),
        corpus=sha(corpus),
        ideas=sha(ideas),
    )
    out.mkdir()
    save(out / "evidence.json", report)
    save(out / "ledger.json", rows)
    save(
        out / "reference.json",
        [dict(id=i, forward=a, reverse=b) for i, (a, b) in gold.items()],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
