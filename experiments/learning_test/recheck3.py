"""Separate recheck of learning test 3: own counting and own scoring; imports no project code. Needs the extracted snapshot files."""
import gzip,json,glob,itertools,collections,random,sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R=str(Path(__file__).resolve().parents[2])+'/';T=R+'experiments/learning_test/test3/';D=R+'data/raw/openalex_snapshot/'
SIX=['popularity','growing','similarity','path','shared','spread']
P={int(p.split('/')[-1].split('_')[0]):json.load(gzip.open(p,'rt')) for p in sorted(glob.glob(T+'*_picks.json.gz'))}
ids=json.load(open(D+'keywords.json'))[0];no={k:i for i,k in enumerate(ids)}
W=collections.defaultdict(set)
for r in P.values():
    for k,t in r['topics'].items():
        for l in t['picks'].values(): W[no[k]].update(no[x] for x in l)
A=np.zeros(len(ids)+1,bool);A[list(W)]=True
def one(p):
    Z=np.load(p);kw=Z['kw'];e=np.cumsum(Z['n'].astype(np.int64));s=e-Z['n'];c=collections.Counter()
    for w in np.unique(np.searchsorted(e,np.flatnonzero(A[kw]),side='right')):
        S=set(kw[s[w]:e[w]].tolist())
        for a in S:
            if a in W:
                for b in S&W[a]: c[a,b]+=1
    y=Z['year'];return c,(int(y.min()),int(y.max())) if len(y) else None
def count(d):
    c=collections.Counter();lo,hi=9999,0
    with ProcessPoolExecutor(4) as ex:
        for x,y in ex.map(one,glob.glob(D+d+'/*.npz'),chunksize=8):
            c.update(x)
            if y: lo,hi=min(lo,y[0]),max(hi,y[1])
    print(d,'years',lo,hi,flush=True);return c
if __name__=='__main__':
    b,a=count('before'),count('after');O=json.load(gzip.open(T+'outcomes.json.gz','rt'))
    print('picks',sum(map(len,O.values())),'| counts differing from the main code',sum(a[no[k.split('|',1)[1]],no[x]]!=n for k,d in O.items() for x,n in d.items()),'| picks linked before 2020',sum(b[q,x]>0 for q,v in W.items() for x in v))
    for g in('gate1','gate2'):
        M={q:np.array([np.mean([sum(a[no[k],no[x]]>=2 for x in t['picks'][f'{g}|{q}'])/10 for k,t in r['topics'].items()]) for r in P.values()]) for q in SIX+['learned','transferred']}
        print(g,{q:round(100*v.mean(),2) for q,v in M.items()},'fields beating all six',sum(all(M['learned'][i]>M[q][i] for q in SIX) for i in range(len(P))))
        for q in SIX:
            d=M['learned']-M[q];rng=np.random.default_rng(5);bt=d[rng.integers(0,len(d),(20000,len(d)))].mean(1);sg=(rng.choice([-1,1],(20000,len(d)))*d).mean(1)
            print('  vs',q,round(100*d.mean(),2),np.round(100*np.percentile(bt,[2.5,97.5]),2),'sign-flip p',(1+(abs(sg)>=abs(d.mean())-1e-15).sum())/20001,'fields won',int((d>0).sum()),'ratio',round(M['learned'].mean()/M[q].mean(),2))
