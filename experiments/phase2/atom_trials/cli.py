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
    args = parser.parse_args()
    papers = list(unique(json.loads(args.papers.read_text())))
    lib = Library(papers)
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
    arms = {
        name: dict(paths=lib.compose(args.question, name == "typed"))
        for name in ("typed", "free")
    }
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
                from direction import annotate

                annotate(row)
            print(json.dumps(row))


if __name__ == "__main__":
    main()
