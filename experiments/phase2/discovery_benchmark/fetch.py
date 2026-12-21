import concurrent.futures
import hashlib
import json
import subprocess
from pathlib import Path


def fetch(k):
    p = Path(k)
    p.parent.mkdir(exist_ok=True)
    if (
        not p.exists()
        or hashlib.sha256(p.read_bytes()).hexdigest() != manifest[k]["sha256"]
    ):
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-time",
                "480",
                "--retry",
                "2",
                "https://huggingface.co/alejandrohdez/alien-models/resolve/main/" + k,
                "-o",
                k,
            ],
            check=True,
        )
    assert hashlib.sha256(p.read_bytes()).hexdigest() == manifest[k]["sha256"]
    print(k, flush=True)


manifest = json.load(open("models.json"))["files"]
with concurrent.futures.ThreadPoolExecutor(6) as ex:
    list(
        ex.map(
            fetch,
            [
                k
                for k in manifest
                if k.startswith("temporal") and k.endswith((".pt", "mapping.json"))
            ],
        )
    )
