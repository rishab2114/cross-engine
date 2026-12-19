"""M1 scientific records. Exact spans are evidence. Parsed roles are interpretations."""

import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hybrid"))
from corpus import Encoder, cached, digest
from discover import extract

__all__ = [
    "Encoder",
    "Inventory",
    "Span",
    "Transform",
    "cached",
    "digest",
    "normalize",
    "parse",
    "spans",
    "verify",
]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Span(Record):
    work: str
    version: str
    locator: str
    source: str | None
    section: str
    subsection: str | None
    start: int
    end: int
    text: str
    context: tuple[str, ...]
    roles: tuple[str, ...]
    uncertainty: tuple[str, ...]
    year: str | None

    @property
    def key(self):
        return digest([self.version, self.locator, self.start, self.end, self.text])


class Transform(Record):
    kind: Literal["signed", "affine", "feedback", "delay", "procedure", "balance"]
    inputs: tuple[str, ...]
    output: str
    state: str | None = None
    operation: str
    parameters: dict[str, str] = {}
    input_unit: str | None = None
    output_unit: str | None = None
    conditions: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    uncertainty: tuple[str, ...] = ()
    interpretation: Literal["parsed", "cue"] = "parsed"

    @property
    def key(self):
        return digest(["m1.1", self.model_dump()])


def normalize(text):
    return " ".join(text.casefold().split())


def spans(paper):
    """Each offset is a Unicode character index into one original JSON string."""
    version = digest(paper)
    for field in ("abstract", "passages"):
        data = paper.get(field, [])
        items = data if isinstance(data, list) else [data]
        for i, entry in enumerate(items):
            path = f"/{field}" + (f"/{i}" if isinstance(data, list) else "")
            meta = entry if isinstance(entry, dict) else {}
            raw = entry if isinstance(entry, str) else entry["text"]
            if isinstance(entry, dict):
                path += "/text"
            sentences = list(re.finditer(r"\S.*?(?:[.!?](?=\s|$)|\Z)", raw, re.DOTALL))
            texts = [m.group().rstrip() for m in sentences]
            item = {"id": paper["id"], "title": paper["title"], "abstract": texts}
            labels = paper.get("pred_labels") if field == "abstract" else None
            if labels is not None:
                if isinstance(data, list):
                    if len(labels) != len(data) or len(texts) != 1:
                        raise ValueError("Unaligned list labels")
                    item["pred_labels"] = [labels[i]]
                else:
                    item["pred_labels"] = labels
            for j, a in enumerate(extract(item)):
                begin = sentences[j].start()
                context = a["context"]
                if (
                    isinstance(data, list)
                    and field == "abstract"
                    and all(isinstance(v, str) for v in items)
                ):
                    context = items[max(i - 1, 0) : i + 2]
                yield Span(
                    work=str(paper["id"]),
                    version=version,
                    locator=path,
                    source=paper.get("doi") or paper.get("url"),
                    section=meta.get("section", paper.get("section", field)),
                    subsection=meta.get("subsection", paper.get("subsection")),
                    start=begin,
                    end=begin + len(a["text"]),
                    text=a["text"],
                    context=context,
                    roles=a["roles"],
                    uncertainty=a["uncertainty"],
                    year=str(paper["year"]) if paper.get("year") is not None else None,
                )


def verify(span, paper):
    if span.version != digest(paper) or span.work != str(paper["id"]):
        raise ValueError("Evidence version mismatch")
    obj = paper
    for part in span.locator.split("/")[1:]:
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    if (
        not (0 <= span.start < span.end <= len(obj))
        or obj[span.start : span.end] != span.text
    ):
        raise ValueError("Evidence offsets mismatch")


NUM = r"(?:\d{1,9}(?:\.\d{1,9})?|\.\d{1,9})"
ID = r"[a-zA-Z][a-zA-Z0-9_]{0,39}"
VAR = r"[\w][\w /-]{0,63}?"
UNIT = r"[A-Za-z%µ]+(?:/[A-Za-z]+)?"
UP = {
    "increase",
    "increases",
    "raises",
    "increased",
    "raise",
    "improves",
    "rises",
    "grows",
    "rose",
}
NEG = re.compile(
    r"\b(?:no|not|never|without|cannot|neither|fails? to|failed to|didn't|doesn't)\b",
    re.IGNORECASE,
)


def parse(span):
    s = span.text.strip().rstrip(".")
    if NEG.search(s) or span.text.endswith("?"):
        return None
    conditions, assumptions = (), ()
    scope = re.fullmatch(
        r"(under|when|assuming|if|for) ([^,]+),\s*(.+)", s, re.IGNORECASE
    )
    if scope and not s.lower().startswith("for each "):
        cue, label, s = scope.groups()
        if cue.lower() in ("assuming", "if"):
            assumptions = (normalize(label),)
        else:
            conditions = (normalize(label),)

    def make(kind, src, dst, op, **kw):
        return Transform(
            kind=kind,
            inputs=tuple(src),
            output=dst,
            operation=op,
            conditions=conditions,
            assumptions=assumptions,
            uncertainty=span.uncertainty,
            **kw,
        )

    # Only the following closed grammars can introduce executable coefficients.
    compact = re.sub(r"\s+", "", s.replace("−", "-"))
    if re.search(r"\w\s+\w", s):
        compact = ""
    m = re.fullmatch(rf"({ID})\[t\+1\]=\1\[t\]([+-]{NUM})\*\(({ID})-\1\[t\]\)", compact)
    if m:
        state, gain, ref = m.groups()
        return make(
            "feedback",
            [ref],
            state,
            "error correction",
            state=state,
            parameters={"gain": gain},
        )
    m = re.fullmatch(rf"({ID})\[t\+1\]=\1\[t\]\+({ID})-({ID})", compact)
    if m:
        state, plus, minus = m.groups()
        return make(
            "balance",
            [plus, minus],
            state,
            "accumulate inflow minus outflow",
            state=state,
        )
    m = re.fullmatch(rf"({ID})=([+-]?{NUM})\*({ID})([+-]{NUM})?", compact)
    if m:
        y, gain, x, offset = m.groups()
        return make(
            "affine",
            [x],
            y,
            "scale and shift",
            parameters={"gain": gain, "offset": offset or "0"},
        )
    m = re.fullmatch(
        rf"(?:the )?measurement of ({ID}) is delayed by (one|1) (?:time )?step",
        s,
        re.IGNORECASE,
    )
    if m:
        return make("delay", [m[1]], m[1], "delay", parameters={"steps": "1"})
    m = re.fullmatch(
        rf"for each ({NUM}) ({UNIT}) (increase|decrease) in ({VAR}),\s*({VAR}) (rises|falls|increases|decreases|drops|grows) by ({NUM}) ({UNIT})",
        s,
        re.IGNORECASE,
    )
    if m:
        dx, u, change, x, y, direction, dy, v = m.groups()
        if float(dx) > 0 and float(dy) > 0:
            sign = (
                1 if (direction.lower() in UP) == (change.lower() == "increase") else -1
            )
            return make(
                "signed",
                [normalize(x)],
                normalize(y),
                "increase" if sign > 0 else "decrease",
                parameters={"dx": dx, "dy": dy},
                input_unit=u,
                output_unit=v,
            )
    m = re.fullmatch(
        rf"(?:(increasing|raising|decreasing|lowering) )?({VAR}) (increases?|decreases?|reduces?|raises?|lowers?|increased|decreased|reduced) ({VAR})",
        s,
        re.IGNORECASE,
    )
    if m and not re.search(
        r"\b(by|and|or|than|from|to|with|while|but|may|might|could|can|should|would|will|must|possibly|probably|likely)\b",
        s,
        re.IGNORECASE,
    ):
        change, x, direction, y = m.groups()
        up = (direction.lower() in UP) != (
            (change or "").lower() in ("lowering", "decreasing")
        )
        return make(
            "signed", [normalize(x)], normalize(y), "increase" if up else "decrease"
        )
    # Broader procedure cues carry no executable implication.
    s = " ".join(re.sub(r"(?<=\w)-\r?\n(?=\w)", "", s).split())
    verbs = r"predict|generate|estimate|compute|reduce|extract|produce|measure|identify|detect|classify|encode|calculate|learn|retrieve|find|represent|evaluate|obtain"
    m = re.search(
        rf"\b(?:uses?|using|takes?|employs?|utilizes?|applies|apply) (.+?) to ({verbs}) ([^,;.]+)",
        s,
        re.IGNORECASE,
    )
    if m and len(m[1]) <= 160 and len(m[3]) <= 180:
        return make(
            "procedure",
            [normalize(m[1])],
            normalize(m[3]),
            m[2].lower(),
            interpretation="cue",
        )
    m = re.search(
        rf"\b({verbs})s? ([^,;.]+?) (?:using|via|from|by using) ([^,;.]+)",
        s,
        re.IGNORECASE,
    )
    if m and len(m[2]) <= 160 and len(m[3]) <= 180:
        return make(
            "procedure",
            [normalize(m[3])],
            normalize(m[2]),
            m[1].lower(),
            interpretation="cue",
        )
    return None


class Inventory:
    def __init__(self, papers):
        self.spans, self.transforms = {}, {}
        self.support = defaultdict(list)
        for paper in papers:
            for span in spans(paper):
                verify(span, paper)
                if span.key in self.spans:
                    continue
                self.spans[span.key] = span
                t = parse(span)
                if t:
                    self.transforms[t.key] = t
                    self.support[t.key].append(span.key)
        if not self.spans:
            raise ValueError("No accessible evidence")

    def store(self, db):
        db.execute(
            "create table m1_nodes(id varchar primary key, kind varchar, metadata json)"
        )
        db.execute(
            "create table m1_links(atom varchar, transformation varchar, primary key(atom,transformation))"
        )
        for kind, items in [("atom", self.spans), ("transformation", self.transforms)]:
            if items:
                db.executemany(
                    "insert into m1_nodes values (?,?,?)",
                    [(k, kind, v.model_dump_json()) for k, v in items.items()],
                )
        links = [(span, t) for t, refs in self.support.items() for span in refs]
        if links:
            db.executemany("insert into m1_links values (?,?)", links)
