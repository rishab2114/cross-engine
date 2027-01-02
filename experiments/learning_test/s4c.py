"""Science4Cast benchmark (Krenn et al. 2023, Zenodo 7882892): safe reader and feature blocks. The files are pickles from outside, so only plain numpy arrays may be built."""
import io, pickle, sys, zipfile
from datetime import date
from pathlib import Path
import numpy as np
ZIP = Path(__file__).resolve().parents[2] / "data/raw/science4cast/s4c.zip"
CUTS, EDGES, DELTAS = (0, 5, 25), (1, 3), (1, 3, 5)
day = lambda y: (date(y, 12, 31) - date(1990, 1, 1)).days      # the benchmark's own rule: edges strictly before 31 December


class Safe(pickle.Unpickler):
    OK = {("numpy", "ndarray"), ("numpy", "dtype"), ("numpy.core.multiarray", "_reconstruct"), ("numpy.core.multiarray", "scalar"), ("numpy._core.multiarray", "_reconstruct"), ("numpy._core.multiarray", "scalar"), ("_codecs", "encode")}
    def find_class(self, mod, name):
        if (mod, name) not in self.OK:
            raise pickle.UnpicklingError(f"refused {mod}.{name}")
        return super().find_class(mod.replace("numpy.core", "numpy._core") if mod.startswith("numpy.core") and np.__version__ >= "2" else mod, name)


def member(d, c, w):
    with zipfile.ZipFile(ZIP) as z:
        return next(n for n in z.namelist() if n.endswith(f"delta_{d}_cutoff_{c}_minedge_{w}.pkl") and "__MACOSX" not in n)


def load(d, c, w):
    with zipfile.ZipFile(ZIP) as z, z.open(member(d, c, w)) as f:
        E, P, y, start, delta, cut, k = Safe(io.BufferedReader(f, 1 << 20)).load()
    assert (delta, cut, k) == (d, c, w); return np.asarray(E), np.asarray(P).astype(np.int32), np.asarray(y).astype(bool), int(start)
