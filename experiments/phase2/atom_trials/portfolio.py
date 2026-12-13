"""Export every retained path as a reviewable experiment. Private excerpts stay local."""

from pathlib import Path
import json
import sys
from discover import ACTIONS

TESTS = {
    "analogy": (
        "transferring the mechanism under the third source’s conditions",
        "the original method without the transfer",
    ),
    "complement": (
        "feeding the second source’s output into the third under the first source’s constraint",
        "the third method without that output and a shuffled-output control",
    ),
    "substitution": (
        "implementing the second mechanism inside the third method",
        "the original first method at matched cost",
    ),
    "constraint": (
        "applying the second method under the first limitation",
        "the original approach with and without the limitation",
    ),
    "mathematical": (
        "using the shared structure in the third method",
        "a parameter-matched model without the structural restriction",
    ),
    "contradiction": (
        "stratifying the first two claims using the design in the third",
        "a pooled model that ignores the differing conditions",
    ),
    "multi": (
        "applying the second method to the first problem under the third finding’s conditions",
        "the current method and each component alone",
    ),
    "gap": (
        "applying the second method to the gap using the third study’s design",
        "the original approach under the same design",
    ),
}


def proposals(folder, label):
    data = json.loads((folder / (label + ".revised")).read_text())
    atoms = list(map(json.loads, (folder / (label + ".bound")).open()))
    for q, r in data["questions"].items():
        for arm in ("typed", "free"):
            for rank, p in enumerate(r["arms"][arm]["paths"], 1):
                op = p["operator"]
                nodes = [atoms[i] for i in p["path"]]
                terms = sorted({w for link in p["links"] for w in link})
                active, control = TESTS[op]
                bridge = " / ".join(terms) or "unresolved mapping"
                alternatives = [
                    i
                    for i, a in enumerate(atoms)
                    if "contradiction" in a["roles"]
                    and a["work"] not in {x["work"] for x in nodes}
                    and any(t in a["text"].lower() for t in terms)
                ][:3]
                yield dict(
                    question=q,
                    arm=arm,
                    rank=rank,
                    operator=op,
                    sources=nodes,
                    assumed_roles=p["roles"],
                    inferred_links=p["links"],
                    action=ACTIONS[op],
                    hypothesis=f"For {q}, test {active} via {bridge}.",
                    assumptions="Check variable meanings, direction, units, population and scope at each link.",
                    prediction="Higher held-out utility for the objective than each control.",
                    experiment=f"Predefine a task metric and independent units. Pair trials against {control}. Randomize order and blind outcome raters.",
                    failure="A nonpositive upper paired confidence bound contradicts benefit. An interval spanning zero is inconclusive.",
                    limitations="Roles are lexical guesses. A metric, effect size, power analysis and feasibility review remain necessary.",
                    possible_counterevidence=[atoms[i] for i in alternatives],
                    prior_art_query=q + " " + bridge,
                    prior_art_status="unverified",
                    evidence_status="Excerpts support investigation only. No direct support for the combined effect established.",
                )


if __name__ == "__main__":
    for label in ("history", "self"):
        for p in proposals(Path(sys.argv[1]), label):
            print(json.dumps(p))
