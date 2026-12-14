"""Ad hoc questions on authorized JSON papers. No model or service required."""

import argparse
import json
from pathlib import Path
import tempfile
from run import Library, unique
from portfolio import proposals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("papers", type=Path)
    parser.add_argument("question")
    parser.add_argument("--facet", help="Search a single role instead of composing")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument(
        "--direction",
        action="store_true",
        help="Annotate complementary proposals with dependency evidence",
    )
    parser.add_argument(
        "--chains",
        action="store_true",
        help="Find resource matches for top question-relevant needs",
    )
    parser.add_argument(
        "--size", type=int, help="Atoms per combination (default up to three)"
    )
    parser.add_argument(
        "--width", type=int, default=4, help="Proposal budget per strategy and arm"
    )
    parser.add_argument(
        "--seed", type=int, default=13, help="Reproducible exploration seed"
    )
    parser.add_argument(
        "--replay-dec13",
        action="store_true",
        help="Restricted legacy strategy for reproducing the prior study",
    )
    args = parser.parse_args()
    if args.replay_dec13 and (
        args.size is not None or args.width != 4 or args.seed != 13
    ):
        parser.error("Replay uses fixed historical settings")
    papers = list(unique(json.loads(args.papers.read_text()), legacy=args.replay_dec13))
    if not papers:
        parser.error("no usable papers")
    lib = Library(papers, legacy=args.replay_dec13)
    if args.chains:
        from direction import find_chains

        scores = (lib.X @ lib.v.transform([args.question]).T).toarray().ravel()
        anchors = [
            int(i)
            for i in (-scores).argsort(kind="stable")
            if scores[i] > 0 and "constraint" in lib.atoms[i]["roles"]
        ][: args.limit]
        for chain in find_chains(lib.atoms, anchors):
            print(json.dumps(chain))
        return
    if args.facet:
        if args.facet not in lib.roles:
            parser.error(
                "No such populated facet. Available: " + ", ".join(sorted(lib.roles))
            )
        for a, s in lib.search(args.question, args.facet, args.limit):
            print(json.dumps(dict(score=s, atom=a)))
        return
    arms = {}
    for name in ("typed", "free"):
        if args.replay_dec13:
            paths = lib.benchmark_compose(args.question, name == "typed")
        else:
            try:
                paths = lib.compose(
                    args.question,
                    name == "typed",
                    width=args.width,
                    size=args.size,
                    seed=args.seed,
                )
            except ValueError as exc:
                parser.error(str(exc))
        arms[name] = dict(paths=paths)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "user.revised").write_text(
            json.dumps(dict(questions={args.question: dict(arms=arms)}))
        )
        (folder / "user.bound").write_text(
            "".join(json.dumps(a) + "\n" for a in lib.atoms)
        )
        for row in proposals(folder, "user"):
            if args.direction:
                try:
                    from direction import annotate

                    annotate(row)
                except Exception as exc:
                    # The optional parser must not truncate a discovery stream.
                    row["direction_check"] = {
                        "status": "unavailable",
                        "error": type(exc).__name__,
                    }
            print(json.dumps(row))


if __name__ == "__main__":
    main()
