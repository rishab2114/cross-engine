"""Sensitivity only. Does not load any study outcomes or alter registered inference."""
import json
import numpy as np
import scipy
from scipy.stats import rankdata, wilcoxon


def count_contrast(a, b, slots=10):
    """Diagnostic on the fixed shortlist lattice. Reject arbitrary continuous inputs."""
    x, y = np.asarray(a, float), np.asarray(b, float)
    if x.ndim!=1 or not len(x) or x.shape!=y.shape or type(slots) is not int or slots<=0:
        raise ValueError('Expected two equal nonempty vectors of fixed-denominator rates')
    for v in (x,y):
        if not np.all((0<=v)&(v<=1)) or not np.allclose(v*slots,np.rint(v*slots),atol=1e-10,rtol=0):
            raise ValueError('Not a fixed-denominator rate')
    d = np.rint(x*slots).astype(int)-np.rint(y*slots).astype(int)
    ranks = rankdata(abs(d[d!=0]))
    return dict(p=float(wilcoxon(d,zero_method='pratt',alternative='two-sided').pvalue) if d.any() else 1.,
                mean_diff=float(d.mean()/slots),
                rank_biserial=float(ranks@np.sign(d[d!=0])/ranks.sum()) if d.any() else 0.)


def run():
    from discovery.analysis import paired_test
    x = np.array([.4]*20+[.2]*20)
    y = np.full(40,.3)
    out = dict(scipy=scipy.__version__,seed=20261212,draws=10000,
               balanced=dict(current=paired_test(x,y),counts=count_contrast(x,y)))
    rng = np.random.default_rng(out['seed'])
    for p in (.05,.2,.5):
        a,b = rng.binomial(10,p,size=(2,out['draws'],40))
        raw,counts = [wilcoxon(d,axis=1,zero_method='pratt',alternative='two-sided').pvalue
                      for d in (a/10-b/10,a-b)]
        assert np.isfinite(raw).all() and np.isfinite(counts).all()
        out[str(p)] = dict(rate_only=int(((raw<.05)&(counts>=.05)).sum()),
                           count_only=int(((raw>=.05)&(counts<.05)).sum()),
                           both=int(((raw<.05)&(counts<.05)).sum()),
                           rejection_rate_float=float((raw<.05).mean()),
                           rejection_rate_count=float((counts<.05).mean()))
    return out


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
