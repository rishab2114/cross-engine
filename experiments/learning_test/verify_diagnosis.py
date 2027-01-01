"""Why the snapshot check missed its 95% bar (test 2's topics, papers to 2019 only). Run from the repository root."""
import sys,json,gzip,numpy as np
sys.path.insert(0,'experiments/learning_test')
import snapshot as s
B=json.load(gzip.open('experiments/learning_test/test2_before.json.gz','rt'));ids=s.vocab()[0];no={k:i for i,k in enumerate(ids)}
C=s.cotags('before',[no[k] for k in B])
A=[];S=[];T=[];unk=0;rat=[]
for k,d in B.items():
    r=C[no[k]];own=(d.get(k),int(r[no[k]]));rat.append(own[1]/own[0] if own[0] else np.nan)
    for x in set(d)|{ids[i] for i in np.flatnonzero(r)}:
        if x==k: continue
        if x not in no: unk+=1
        A.append(d.get(x,0));S.append(int(r[no[x]]) if x in no else 0)
A=np.array(A);S=np.array(S);print('pairs',len(A),'API keywords unknown to snapshot',unk,'| total counts API',A.sum(),'snapshot',S.sum())
print('works per topic, snapshot/API: median',round(np.nanmedian(rat),4),'range',np.nanpercentile(rat,[0,5,95,100]).round(3))
for lo,hi in((1,1),(2,2),(3,5),(6,20),(21,10**9)):
    m=(A>=lo)&(A<=hi);n=(S>=lo)&(S<=hi);print(f'API count {lo}-{hi}: {m.sum()} pairs, in snapshot {np.mean(S[m]>0):.4f}, within 10% or 1: {np.mean(abs(S[m]-A[m])<=np.maximum(1,.1*A[m])):.4f} | snapshot count {lo}-{hi}: in API {np.mean(A[n]>0):.4f}')
m=(A>0)&(S>0);print('corr log counts',round(np.corrcoef(np.log(A[m]),np.log(S[m]))[0,1],4),'| missing in snapshot',int(((A>0)&(S==0)).sum()),'extra',int(((A==0)&(S>0)).sum()))
L=json.load(open('experiments/learning_test/test2_picks.json'));p=[(k,x) for k in L for g in('gate1','gate2') for v in L[k][g].values() for x in v];p=set(p)
print('test 2 picks (new by API)',len(p),'already linked in snapshot',sum(C[no[k]][no[x]]>0 for k in L for kk,x in p if kk==k))
