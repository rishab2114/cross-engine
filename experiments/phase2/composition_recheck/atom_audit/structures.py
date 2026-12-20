"""Role hints and stable cross-view indexing. Never treat a grammatical slot as a verified interface."""

from sklearn.feature_extraction.text import TfidfVectorizer

PRODUCE = {
    "produce",
    "provide",
    "generate",
    "derive",
    "obtain",
    "predict",
    "calculate",
    "estimate",
    "yield",
    "measure",
    "create",
}
USE = {"use", "apply", "require", "need", "employ", "utilize", "incorporate", "combine"}
EFFECT = {
    "raise",
    "reduce",
    "increase",
    "decrease",
    "lower",
    "affect",
    "improve",
    "influence",
    "contribute",
    "cause",
    "lead",
    "result",
    "drive",
    "enable",
}


def hints(r):
    v = r["lemma"]
    sub, obj = r["subject"]["text"], r["complement"]["text"]
    prep = (r["preposition"] or {}).get("text", "").lower()
    if v in PRODUCE | USE:
        operand = sub if r["passive"] else obj
        return ("output" if v in PRODUCE else "input", operand)
    if v in EFFECT and not r["passive"]:
        if v == "result" and prep == "from":
            return "influence", (obj, sub)
        if v == "lead" and prep != "to":
            return "unknown", None
        return "influence", (sub, obj)
    return "unknown", None


def zones(r):
    role, v = hints(r)
    inputs = outputs = ""
    if role == "influence":
        inputs, outputs = v
    elif role == "input":
        inputs = v
    elif role == "output":
        outputs = v
    return inputs, outputs


def search(rows, query):
    # Build a set in canonical order and rank every ordered cross-work pair.
    records = sorted(rows, key=lambda r: r["uid"])
    if len({r["uid"] for r in records}) != len(records):
        raise ValueError("duplicate occurrence")
    args = [zones(r) for r in records]
    texts = [r["parent"]["text"] for r in records]
    lex = TfidfVectorizer(
        stop_words="english", ngram_range=(1, 2), sublinear_tf=True
    ).fit(texts)
    relevance = (lex.transform(texts) @ lex.transform([query]).T).toarray().ravel()
    bridges = (
        lex.transform([o for i, o in args]) @ lex.transform([i for i, o in args]).T
    ).toarray()
    ranks = []
    for i, a in enumerate(records):
        for j, b in enumerate(records):
            if a["work"] == b["work"]:
                continue
            # Lexical overlap of inferred roles. Keep speculative and low-ranked pairs.
            ranks.append(
                dict(
                    pair=[a["uid"], b["uid"]],
                    bridge=float(bridges[i, j]),
                    query=float(relevance[i] + relevance[j]),
                    explicit_roles=bool(args[i][1] and args[j][0]),
                    left=args[i][1],
                    right=args[j][0],
                )
            )

    def ordered(keys):
        return sorted(ranks, key=lambda r: (*[-r[k] for k in keys], *r["pair"]))

    return {
        "context": ordered(["query"]),
        "roles": ordered(["bridge", "explicit_roles", "query"]),
    }
