"""python3 backup.py save | restore. Paper ids are dropped (the test never uses them); order and keywords are kept."""
import gzip, io, json, lzma, sys, tarfile
from pathlib import Path
H = Path(__file__).parent; RAW = H.parents[1] / "data/raw/learning_test"; F = H / "papers.tar.xz"
if sys.argv[1] == "save":
    with tarfile.open(F, "w:xz", preset=6) as t:
        for p in sorted(RAW.glob("*.tsv.gz")):
            b = "".join("\t" + l.split("\t", 1)[1] for l in gzip.open(p, "rt")).encode()
            i = tarfile.TarInfo(p.name[:-3]); i.size = len(b); t.addfile(i, io.BytesIO(b))
        for n in ("final.joblib",):
            t.add(RAW / n, n)
    print(F.stat().st_size / 1e6, "MB")
else:
    RAW.mkdir(parents=True, exist_ok=True)
    with tarfile.open(F) as t:
        for i in t.getmembers():
            out, b = RAW / Path(i.name).name, t.extractfile(i).read()
            if i.name.endswith(".tsv"):
                gz = RAW / (Path(i.name).name + ".gz")
                if not gz.exists():
                    gz.write_bytes(gzip.compress(b))
            elif not out.exists():
                out.write_bytes(b)
