from itertools import product
import json
from schedule import optimum


def predictions(a,b,r,ordered):
    free = max(0,min(a,r)-max(0,a-b))
    return dict(additive=0,original=min(a,r),independent=free,typed=0 if ordered else free)


def run():
    optimum.cache_clear()
    rows = []
    for a,b,r,ordered in product([7,9,11],[2,7,10,13],[0,1,4,7,10,14],[False,True]):
        pred = predictions(a,b,r,ordered)
        base,cap,early,joint = [optimum(a,b,t,c,ordered) for t,c in [(r,1),(r,2),(0,1),(0,2)]]
        rows.append(dict(a=a,b=b,r=r,ordered=ordered,predictions=pred,
                         makespans=[base,cap,early,joint],observed=cap+early-base-joint))
    summary = {}
    for name in rows[0]['predictions']:
        errors = [abs(x['predictions'][name]-x['observed']) for x in rows]
        summary[name] = dict(exact=errors.count(0),n=len(errors),mae=sum(errors)/len(errors))
    return dict(summary=summary,unique_solves=optimum.cache_info().misses,rows=rows)


if __name__=='__main__':
    print(json.dumps(run(),indent=1))
