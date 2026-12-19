"""Bind a local proportional law to explicitly declared variables, units and conditions."""

import re
from collections import defaultdict
from itertools import permutations

from sympy import Rational

from reasoning import compose, convert
from representation import ID, NUM, Transform, normalize

SYMBOL = re.compile(rf"({ID})\s*=\s*({ID})\s*[×*]\s*({ID})")
DECL = re.compile(
    rf"(?:Here |where )?({ID}) (?:denotes|represents|is) ([\w -]+?) (?:\(([A-Za-z]+)\)|in ([A-Za-z]+))"
)
PARAM = re.compile(
    rf"(?:Here |where )?({ID})\s*=\s*([+-]?{NUM})\s+([A-Za-z]+)/([A-Za-z]+)"
)


def bind(inv):
    """One equation per supplied passage. No variable lookup across paper boundaries."""
    groups = defaultdict(list)
    for a in inv.spans.values():
        groups[a.version, a.locator].append(a)
    for group in groups.values():
        laws = []
        names = defaultdict(list)
        gains = defaultdict(list)
        scope = []
        uncertain = []
        for s in group:
            text = " ".join(s.text.removesuffix(".").split())
            if m := SYMBOL.fullmatch(text):
                laws.append((s, m.groups()))
            elif m := DECL.fullmatch(text):
                names[m[1]].append((normalize(m[2]), m[3] or m[4], s.key))
            elif m := PARAM.fullmatch(text):
                gains[m[1]].append((Rational(m[2]), m[3], m[4], s.key))
            elif m := re.fullmatch(
                r"(?:Measurements were taken|Measured) (?:at|under) (.+)", text
            ):
                scope.append((m[1], s.key))
            else:
                uncertain.append(s.key)
        for law, (y, k, x) in laws:
            issues = []
            row = {
                "law": law.key,
                "symbols": {"output": y, "parameter": k, "input": x},
                "status": "unresolved",
                "issues": issues,
                "transformation": None,
                "passage": [s.key for s in group],
                "scope": scope,
            }
            if len(laws) != 1 or len({x, y, k}) < 3:
                issues.append("ambiguous equation")
            if uncertain or len(scope) > 1:
                issues.append("unresolved context")
            if (
                len(names[x]) != 1
                or len(names[y]) != 1
                or len(gains[k]) != 1
                or names[k]
                or gains[x]
                or gains[y]
            ):
                issues.append("missing or ambiguous ownership")
            if not issues:
                a, u, src = names[x][0]
                b, v, dst = names[y][0]
                gain, num, den, owner = gains[k][0]
                row.update(input_span=src, output_span=dst, parameter_span=owner)
                before, after = convert(u, den), convert(num, v)
                if before is None or after is None:
                    issues.append("incompatible or unknown dimensions")
                elif a == b:
                    issues.append("same role on both sides")
                else:
                    scale = gain * before * after
                    op = Transform(
                        kind="affine",
                        inputs=(a,),
                        output=b,
                        operation="scale and shift",
                        parameters={"gain": str(scale), "offset": "0"},
                        input_unit=u,
                        output_unit=v,
                        conditions=tuple(c for c, _ in scope),
                    )
                    inv.transforms[op.key] = op
                    inv.support[op.key] = list(
                        dict.fromkeys([*inv.support[op.key], *row["passage"]])
                    )
                    row.update(
                        status="conditional", transformation=op.key, gain=str(scale)
                    )
            yield row


def investigate(inv):
    records = list(bind(inv))
    ids = sorted({r["transformation"] for r in records if r["transformation"]})
    paths = [compose(inv, list(pair)) for pair in permutations(ids, 2)]
    return {"bindings": records, "paths": paths}


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path

    from representation import Inventory

    data = json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(investigate(Inventory(data)), indent=2))
