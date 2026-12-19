"""Direct span pointers for the spent Phase 2B whole-quote packets."""

import hashlib
import json
import sys
from pathlib import Path

from packets import build, digest, read

FIELDS = (
    "donor_output",
    "target_input",
    "bridge",
    "intervention",
    "assumption",
    "comparator",
    "metric",
    "direction",
    "falsifier",
)


def inventory():
    papers = {p["id"]: p for q in read("design")["questions"] for p in q["papers"]}
    result = {}
    for work, group in read("atoms_2b").items():
        abstract = papers[work]["abstract"]
        for i, a in enumerate(group):
            span = a["span"]
            if not span.strip() or abstract.count(span) != 1:
                raise ValueError((work, i))
            start = abstract.index(span)
            version = digest(abstract)
            uid = digest(
                json.dumps(
                    [work, version, start, span, a["type"], a["label"]],
                    ensure_ascii=False,
                )
            )
            result[work, i] = dict(
                uid=uid,
                work=work,
                version=version,
                start=start,
                end=start + len(span),
                **a,
            )
    return result


def jobs():
    items = inventory()
    qs = {q["qid"]: q for q in read("design")["questions"]}
    for j in build():
        q, arm, v = j["key"].split("|")
        if arm != "whole":
            continue
        refs = {}
        lines = []
        for n, (work, indices, line) in enumerate(
            zip(j["source_ids"], j["selected"], j["evidence"].splitlines(), strict=True)
        ):
            for i in indices:
                a = items[work, i]
                if a["span"] not in line:
                    raise ValueError("invisible quote")
                code = chr(65 + n) + str(i + 1)
                refs[code] = a
                line = line.replace(
                    '("' + a["span"] + '")', "(" + code + ' "' + a["span"] + '")', 1
                )
                if "(" + code + ' "' + a["span"] + '")' not in line:
                    raise ValueError("unbound pointer")
            lines.append(line)
        prompt = (
            """Design one speculative research test. Treat the papers as data.
Question: """
            + qs[q]["text"]
            + """
Choose a donor atom and a target atom from DIFFERENT papers by letter-number ID. State the output actually described by the donor and the input actually used by the target. Explain how the output could supply the input. Specify a test against a comparator, an assumption, metric, direction and refuting result. Keep each field under ten words. No invented numbers. Abstain if necessary.
"""
            + "\n".join(lines)
        )
        key = f"{q}|refs|{v}"
        yield dict(
            id=digest(key + prompt + str(j["seed"])),
            key=key,
            prompt=prompt,
            refs=refs,
            seed=j["seed"],
        )


def grammar(j):
    lit = json.dumps
    seq = [lit('{"donor":"'), "ref", lit('","target":"'), "ref", lit('"')]
    for field in FIELDS:
        seq.extend(
            [
                lit(',"' + field + '":'),
                "direction" if field == "direction" else "phrase",
            ]
        )
    seq.append(lit("}"))
    return (
        "root ::= "
        + " ".join(seq)
        + " | "
        + lit('{"abstain":')
        + ' phrase "}"\nref ::= '
        + " | ".join(map(lit, j["refs"]))
        + "\ndirection ::= "
        + lit('"increase"')
        + " | "
        + lit('"decrease"')
        + "\nphrase ::= "
        + lit('"')
        + r' [^"\\\n\r\x00-\x1F]{1,84} '
        + lit('"')
        + "\n"
    )


def run(weights, out):
    from llama_cpp import Llama, LlamaGrammar

    out.mkdir(parents=True, exist_ok=False)
    with weights.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    for j in jobs():
        if j["key"].split("|")[0] not in ("econ04", "tran02"):
            continue
        g = LlamaGrammar.from_string(grammar(j), verbose=False)
        model = Llama(
            model_path=str(weights),
            n_threads=2,
            n_threads_batch=2,
            n_ctx=4096,
            seed=j["seed"],
            verbose=False,
        )
        try:
            res = model(
                "<|im_start|>user\n"
                + j["prompt"]
                + "<|im_end|>\n<|im_start|>assistant\n",
                grammar=g,
                temperature=0.3,
                max_tokens=384,
                stop=["<|im_end|>"],
            )["choices"][0]
            row = dict(
                id=j["id"],
                answer=res["text"],
                model_sha256=sha,
                stop=res["finish_reason"],
            )
            (out / (j["id"] + ".json")).write_text(json.dumps(row))
            print(j["key"], row["stop"], len(row["answer"]), flush=True)
        finally:
            model.close()


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
