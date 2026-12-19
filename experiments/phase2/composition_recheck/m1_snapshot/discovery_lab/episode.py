"""Offline M1 development episodes. Output directories are single-use."""

import argparse
import json
import random
import time
from collections import Counter
from hashlib import file_digest
from pathlib import Path

import duckdb

from alignment import Search, rank_bridges
from bindings import bind
from reasoning import portfolio
from representation import Encoder, Inventory, digest


def hash_file(p):
    with open(p, "rb") as f:
        return file_digest(f, "sha256").hexdigest()


def explore(inv, question, ranks, model):
    keys = list(inv.spans)
    chosen = []
    for view in ("dense", "lexical", "bm25"):
        for hit in ranks.get(view, {}).get("atom", []):
            if all(inv.spans[k].work != inv.spans[hit["id"]].work for k in chosen):
                chosen.append(hit["id"])
                break
    for name, refs in [
        ("random", random.Random(13).sample(keys, min(3, len(keys)))),
        ("ranked", chosen),
    ]:
        yield {
            "id": digest([name, question, refs]),
            "operator": name,
            "support": refs,
            "status": "speculative",
            "question": question,
            "unresolved": ["mechanism", "prediction", "prior art"],
        }
    if model:
        from decode import prompt
        from llama_cpp import Llama

        request = prompt(
            question[:300],
            {
                "action": "Map roles and propose a test of a transferred mechanism",
                "sources": [
                    {"title": inv.spans[k].work, "text": inv.spans[k].text}
                    for k in chosen
                ],
            },
        )
        from contextlib import closing

        with closing(
            Llama(
                model_path=str(model),
                n_ctx=2048,
                n_threads=2,
                n_threads_batch=2,
                verbose=False,
                seed=13,
            )
        ) as llm:
            answer = llm(request, max_tokens=180, temperature=0, stop=["<|im_end|>"])[
                "choices"
            ][0]
        yield {
            "id": digest([request, answer]),
            "operator": "local_llm",
            "support": chosen,
            "status": "speculative",
            "prompt_hash": digest(request),
            "response": answer["text"],
            "stop": answer["finish_reason"],
        }


def run(source, dest, question, dense=None, llm=None):
    dest.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    papers = json.loads(source.read_text())
    inv = Inventory(papers)
    records = list(bind(inv))
    (dest / "bindings.json").write_text(json.dumps(records, indent=2))
    index = Search(inv, Encoder(*dense) if dense else None, dest.parent / ".m1-cache")
    ranks = index.query(question)
    (dest / "rankings.json").write_text(json.dumps(ranks, indent=2))
    proposals = list(portfolio(inv))
    (dest / "bridges.json").write_text(json.dumps(rank_bridges(index, proposals)))
    proposals.extend(explore(inv, question, ranks, llm))
    with duckdb.connect(str(dest / "records.duckdb")) as db:
        db.begin()
        inv.store(db)
        db.execute(
            "create table m1_proposals(id varchar primary key, operator varchar, payload json)"
        )
        db.executemany(
            "insert into m1_proposals values (?,?,?)",
            [(p["id"], p["operator"], json.dumps(p)) for p in proposals],
        )
        db.commit()
    (dest / "portfolio.jsonl").write_text(
        "".join(json.dumps(p) + "\n" for p in proposals)
    )
    manifest = {
        "question": question,
        "input_hash": digest(papers),
        "records": len(papers),
        "works": len({s.work for s in inv.spans.values()}),
        "spans": len(inv.spans),
        "mapped_spans": len({a for spans in inv.support.values() for a in spans}),
        "transformations": Counter(t.kind for t in inv.transforms.values()),
        "proposals": Counter(p["status"] for p in proposals),
        "operators": Counter(p["operator"] for p in proposals),
        "seed": 13,
        "elapsed_s": time.perf_counter() - start,
        "models": [hash_file(f) for f in [*(dense or []), *([llm] if llm else [])]],
        "code": {p.name: hash_file(p) for p in Path(__file__).parent.glob("*.py")},
        "outputs": {f.name: hash_file(f) for f in dest.iterdir() if f.is_file()},
        "external_calls": 0,
        "stage": "visible development",
    }
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("dest", type=Path)
    cli.add_argument("question")
    cli.add_argument("--dense", nargs=2, type=Path)
    cli.add_argument("--llm", type=Path)
    print(json.dumps(run(**vars(cli.parse_args()))))
