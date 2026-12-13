from pathlib import Path
import json
import hashlib
import sys

for case, groups in [("heat",[0,1]),("self",[2,3,4])]:
    sets = [json.loads((Path(sys.argv[1])/f"set{i}.json").read_text()) for i in groups]
    docs = [d for s in sets for d in s["docs"]]
    (Path(sys.argv[1])/f"{case}.json").write_text(json.dumps(docs))
    for d in docs:
        d["sha256"] = hashlib.sha256(d.pop("abstract").encode()).hexdigest()
    Path(case+"_sources.json").write_text(json.dumps(sets,indent=2)+"\n")
