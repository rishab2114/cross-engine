"""Replay private proposal paths, perturb the evidence, export only diagnostics."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

import claude_checks as checker

HERE = Path(__file__).resolve().parent
TRIALS = HERE.parent / "atom_trials"
sys.path.insert(0, str(TRIALS))
from discover import Library, digest, unique
from portfolio import proposals, TESTS
from direction_review import sample


def hashed(s):
    return sha256(s.encode()).hexdigest()


def masked(folder):
    rows = sample(folder)
    if len(rows) != 40 or len({r["work"] for r in rows}) != 40:
        raise ValueError("Incomplete review sample")
    return [
        dict(
            id=f"P{i:02}",
            text_sha256=hashed(r["text"]),
            context_sha256=digest(r["context"]),
        )
        for i, r in enumerate(rows, 1)
    ]


def format_fields(r, detail=False):
    # Never manufacture absent metrics or concrete comparator values.
    fields = [
        ("Intervention", r["hypothesis"] if detail else r["action"]),
        ("Assumption", r["assumptions"]),
        ("Predicted change", r["prediction"]),
        ("Failure condition", r["failure"]),
    ]
    if r["operator"] in TESTS:
        fields.append(("Comparator", TESTS[r["operator"]][1]))
    return "\n".join(f"{k}: {v}" for k, v in fields)


def decoy(lib, i, used):
    text = lib.atoms[i]["text"]
    scores = (lib.X @ lib.X[i].T).toarray().ravel()
    options = []
    fallback = []
    for j, a in enumerate(lib.atoms):
        if a["work"] in used or text.casefold() == a["text"].casefold():
            continue
        ratio = len(a["text"].split()) / len(text.split())
        fallback.append(
            (0.75 <= ratio <= 1.25, float(scores[j]), -abs(ratio - 1), -j, ratio)
        )
        if 0.75 <= ratio <= 1.25 and scores[j] > 0:
            options.append((float(scores[j]), -abs(ratio - 1), -j, ratio))
    if not options:
        _, score, _, neg, ratio = max(fallback)
        return -neg, score, ratio, False
    score, _, neg, ratio = max(options)
    return -neg, score, ratio, True


def render(folder, lib, q, arm, path, indices):
    p = dict(
        path,
        path=list(indices),
        source_count=len({lib.atoms[i]["work"] for i in indices}),
        links=[lib.bridge(a, b) for a, b in zip(indices, indices[1:])],
    )
    arms = {name: {"paths": [p] if name == arm else []} for name in ("typed", "free")}
    (folder / "test.revised").write_text(json.dumps({"questions": {q: {"arms": arms}}}))
    return next(proposals(folder, "test"))


def run(lib, folder, original, archive=None):
    meta = json.loads((TRIALS / "open_run.json").read_text())
    expected = (
        meta
        if original
        else json.loads((HERE.parents[1] / "audit_dec14/cli_after.json").read_text())
    )
    q = meta["question"]
    rows = []
    for arm in ["typed", "free"]:
        for rank, p in enumerate(
            lib.compose(q, arm == "typed", seed=13 + int(original and arm == "free")), 1
        ):
            if original:
                for key in ["sampling_seed", "query_overlap", "scoring"]:
                    p.pop(key)
            path = tuple(p["path"])
            cache = {}

            def generate(question, indices, arm=arm, p=p, cache=cache):
                ids = tuple(indices)
                if ids not in cache:
                    cache[ids] = render(folder, lib, question, arm, p, ids)
                return format_fields(cache[ids])

            base = generate(q, path)
            r = cache[path]
            r["rank"] = rank
            if archive is not None and archive[len(rows)] != r:
                raise ValueError(f"Original row mismatch at {len(rows)}")
            used = {a["work"] for a in r["sources"]}
            matches = [decoy(lib, i, used) for i in path]
            effects = []
            single = checker.leave_one_out(generate, q, list(path))[
                "single_source_reproduces"
            ]
            swaps = None
            if all(matches):
                swaps = checker.source_swap(
                    generate, q, list(path), [m[0] for m in matches]
                )["survives_swap"]
            for n, i in enumerate(path):
                match = matches[n]
                variants = {"single": (i,), "drop": path[:n] + path[n + 1 :]}
                if match:
                    variants["swap"] = path[:n] + (match[0],) + path[n + 1 :]
                for kind, ids in variants.items():
                    other = generate(q, ids)
                    changed = cache[ids]
                    same = checker.same_prediction(base, other)
                    if kind == "single" and same != single[n]:
                        raise ValueError("single mismatch")
                    if kind == "swap" and swaps is not None and same != swaps[n]:
                        raise ValueError("swap mismatch")
                    rec = dict(
                        slot=n,
                        kind=kind,
                        same=same,
                        exact_prediction=r["prediction"] == changed["prediction"],
                        exact_hypothesis=r["hypothesis"] == changed["hypothesis"],
                        detailed=checker.same_prediction(
                            format_fields(r, True), format_fields(changed, True)
                        ),
                    )
                    if kind == "swap":
                        rec.update(
                            matched=match[3],
                            cosine=match[1],
                            length_ratio=match[2],
                            decoy_sha256=hashed(lib.atoms[match[0]]["text"]),
                        )
                    effects.append(rec)
            rows.append(
                dict(
                    id=r["candidate_id"],
                    arm=arm,
                    operator=r["operator"],
                    source_count=len(used),
                    prediction=r["prediction"],
                    path=digest(path),
                    hypothesis_hash=hashed(r["hypothesis"]),
                    flags=checker.required_fields(base),
                    effects=effects,
                )
            )
    ids = hashed(json.dumps([r["id"] for r in rows]))
    if len(rows) != 80 or ids != expected["ordered_ids_sha256"]:
        raise ValueError(f"Snapshot mismatch {ids}")
    summary = dict(
        ordered_ids_sha256=ids,
        rows=len(rows),
        distinct_paths=len({r["path"] for r in rows}),
        prediction_strings=Counter(r["prediction"] for r in rows),
        distinct_hypotheses=len({r["hypothesis_hash"] for r in rows}),
        fields={k: sum(bool(r["flags"][k]) for r in rows) for k in rows[0]["flags"]},
    )
    for kind in ["swap", "drop", "single"]:
        subset = [e for r in rows for e in r["effects"] if e["kind"] == kind]
        summary[kind] = dict(
            n=len(subset),
            **{
                key: sum(e[key] for e in subset)
                for key in ["same", "exact_prediction", "exact_hypothesis", "detailed"]
            },
        )
        if kind == "swap":
            matched = [e for e in subset if e["matched"]]
            summary[kind]["matched"] = len(matched)
            summary[kind]["matched_exact"] = sum(e["exact_prediction"] for e in matched)
            summary[kind]["median_cosine"] = median(e["cosine"] for e in matched)
            summary[kind]["stronger_overlap"] = sum(
                e["cosine"] >= 0.20 for e in matched
            )
            summary[kind]["fallback"] = [
                [e["length_ratio"], e["cosine"]] for e in subset if not e["matched"]
            ]
            summary[kind]["full_triplets"] = sum(
                sum(e["kind"] == "swap" and e["matched"] for e in r["effects"]) == 3
                for r in rows
            )
    return summary, rows


if __name__ == "__main__":
    papers, folder, archive, out = map(Path, sys.argv[1:])
    out.mkdir(exist_ok=False)
    lib = Library(list(unique(json.loads(papers.read_text()))))
    snapshot = digest(lib.papers)
    if (
        snapshot
        != json.loads((TRIALS / "receipt.json").read_text())["self"]["input_hash"]
    ):
        raise ValueError("Incorrect work snapshot")
    if lib.atoms != list(
        map(json.loads, (folder / "self.bound").read_text().splitlines())
    ):
        raise ValueError("Atom mismatch")
    if sum(1 for _ in archive.open()) != 80:
        raise ValueError("Incorrect archive length")
    results = {
        "input_hash": snapshot,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }
    packet = masked(folder)
    (out / "masked.json").write_text(json.dumps(packet, indent=2) + "\n")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "test.bound").write_bytes((folder / "self.bound").read_bytes())
        for name in ["original", "paired"]:
            raw = (
                list(map(json.loads, archive.read_text().splitlines()))
                if name == "original"
                else None
            )
            results[name], rows = run(lib, root, name == "original", raw)
            (out / (name + ".jsonl")).write_text(
                "".join(json.dumps(r) + "\n" for r in rows)
            )
    (out / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
