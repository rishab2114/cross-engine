"""Offline transfer benchmark. Separate forecasting and scoring processes."""
import csv,hashlib,itertools,json,sys
from pathlib import Path
import numpy as np

SOURCES={
 'diamonds':('f1cded788e72b05936877e62ef6d9ba3c6a2af0f',['x','y','z'],'carat'),
 'trees':('8a7f656206670d02c95338c68d3b8afb769a199d',['Girth','Height'],'Volume'),
 'penguins':('51fd0fe50c4e01e6f42e54063925571c004ef25a',['bill_length_mm','bill_depth_mm','flipper_length_mm'],'body_mass_g')}
TARGETS=('trees','penguins')

def dump(path,v):
    with path.open('x') as f:json.dump(v,f,indent=2,allow_nan=False)

def group(x):
    return hashlib.sha256(json.dumps(list(x)).encode()).hexdigest()

def read(folder,name):
    sha,axes,y=SOURCES[name]
    file=folder/(name+'.csv')
    raw=file.read_bytes()
    if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=sha:
        raise ValueError('source changed: '+name)
    data={}
    for i,r in enumerate(csv.DictReader(raw.decode().splitlines())):
        try:
            vals=[float(r[k]) for k in axes+[y]]
        except ValueError:continue
        if all(np.isfinite(vals)) and min(vals)>0:data[i]=(vals[:-1],vals[-1])
    return data

def split(data):
    groups={}
    for i,(x,_) in data.items():groups.setdefault(group(x),[]).append(i)
    keys=sorted(groups)
    if len(keys)<=8:raise ValueError('insufficient independent groups')
    return [groups[k][0] for k in keys[:8]], [i for k in keys[8:] for i in groups[k]]

def grid(n):return list(itertools.product(range(4),repeat=n))

def mapped(beta,n):
    choices={}
    for assignment in itertools.product(range(n),repeat=len(beta)):
        if len(set(assignment))!=n:continue
        b=tuple(sum(p for p,j in zip(beta,assignment) if j==k) for k in range(n))
        choices.setdefault(b,[]).append(assignment)
    return choices

def fit(x,y,library):
    profile=[]
    for b in sorted(library):
        error=y-x@b
        c=float(error.mean())
        profile.append(dict(powers=list(b),log_scale=c,mse=float(np.mean((error-c)**2))))
    if not profile:raise ValueError('empty library')
    return sorted(profile,key=lambda a:(a['mse'],a['powers']))

def predict(train_x,train_y,test_x,donor,shuffle):
    x,y=np.log(train_x),np.log(train_y)
    n=x.shape[1]
    full=np.linalg.lstsq(np.column_stack([np.ones(len(x)),x]),y,rcond=None)[0]
    libs={'mean':[(0,)*n],'regression':[tuple(full[1:])],'target_only':grid(n),
        'geometry':[(2,1) if n==2 else (1,1,1)],'transfer':mapped(donor,n),'shuffled':mapped(shuffle,n)}
    profiles={}
    forecasts={}
    for arm,lib in libs.items():
        profile=fit(x,y,lib)
        if isinstance(lib,dict):
            for r in profile:r['assignments']=lib[tuple(r['powers'])]
        best=profile[0]
        profiles[arm]=profile
        forecasts[arm]=np.exp(best['log_scale']+np.log(test_x)@best['powers']).tolist()
    return dict(profiles=profiles,forecasts=forecasts)

def freeze(folder,out):
    out.mkdir(exist_ok=False)
    x,y=zip(*read(folder,'diamonds').values())
    X,Y=np.log(x),np.log(y)
    variants={'observed':Y,'shuffled':np.random.default_rng(73).permutation(Y),'times_z':Y+X[:,2],'over_z':Y-X[:,2]}
    donors={k:fit(X,v,grid(3)) for k,v in variants.items()}
    dump(out/'donor.json',dict(n=len(Y),profiles=donors))
    for name in TARGETS:
        data=read(folder,name)
        train,test=split(data)
        tx,ty=zip(*(data[i] for i in train))
        result=predict(tx,ty,[data[i][0] for i in test],donors['observed'][0]['powers'],donors['shuffled'][0]['powers'])
        dump(out/(name+'.json'),dict(train=train,test=test,**result))
    dump(out/'hashes.json',{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob('*.json'))})

def score(folder,out):
    for name,h in json.loads((out/'hashes.json').read_text()).items():
        if hashlib.sha256((out/name).read_bytes()).hexdigest()!=h:raise ValueError('changed predictions')
    d=json.loads((out/'donor.json').read_text())
    summary=dict(n=d['n'],donors={k:p[0] for k,p in d['profiles'].items()})
    for name in TARGETS:
        data=read(folder,name)
        r=json.loads((out/(name+'.json')).read_text())
        if split(data)!=(r['train'],r['test']):raise ValueError('split drift')
        x,y=zip(*(data[i] for i in r['test']))
        _,idx=np.unique([group(a) for a in x],return_inverse=True)
        idx=idx.ravel()
        n=int(idx.max())+1
        sample=np.random.default_rng(73).integers(n,size=(5000,n))
        counts=np.bincount(idx)[sample].sum(1)
        preds=r['forecasts']
        losses={k:np.abs(np.log(y)-np.log(v)) for k,v in preds.items()}
        arms={}
        for k,v in preds.items():
            delta=losses['transfer']-losses[k]
            boot=np.bincount(idx,weights=delta)[sample].sum(1)/counts
            arms[k]=dict(powers=r['profiles'][k][0]['powers'],male=float(losses[k].mean()),
               mae=float(np.mean(np.abs(np.array(y)-v))),transfer_minus_arm=float(delta.mean()),ci=np.quantile(boot,[.025,.975]).tolist())
        summary[name]=dict(calibration=r['train'],test=len(y),groups=n,arms=arms)
    dump(out/'results.json',summary)
    print(json.dumps(summary,indent=2))
if __name__=='__main__':{'freeze':freeze,'score':score}[sys.argv[1]](*map(Path,sys.argv[2:]))
