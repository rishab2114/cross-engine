"""Typed composition and independent evaluation on constructed scheduling problems."""
from functools import lru_cache
from itertools import product
import json



def compatibility(context):
    required = {'independent':True, 'equal_duration':True, 'renewable':True,
                'release_can_move':True, 'parallel_allowed':True, 'time_unit':'slot'}
    missing = [k for k in required if context.get(k) is None]
    conflict = [k for k,v in required.items() if context.get(k) is not None and context[k]!=v]
    return dict(status='incompatible' if conflict else 'unknown' if missing else 'compatible',
                missing=missing,conflict=conflict)


def compose():
    from gffs.sched.atoms import ATOMS
    ids = ['renewable_capacity','release_dates','precedence']
    base = dict(independent=True,equal_duration=True,renewable=True,release_can_move=True,
                parallel_allowed=True,time_unit='slot')
    examples = [
        ('factory','machine','part availability',base),
        ('computing','worker','input staged',dict(base,release_can_move=None)),
        ('construction','crew','prior inspection complete',dict(base,independent=False,release_can_move=False)),
        ('transport','loading bay','shipment ready',dict(base,equal_duration=False))]
    candidates = []
    for domain,slot,release,context in examples:
        candidates.append(dict(domain=domain,mapping=dict(resource=slot,release=release,duration='service slots',
                               target='time until both jobs finish'),assumptions=context,check=compatibility(context)))
    return dict(atoms={k:ATOMS[k] for k in ids},
                edges=[dict(left=ids[0],right=ids[1],relation='potentially complementary',basis='hypothesis'),
                       dict(left=ids[2],right='parallel execution',relation='incompatible for ordered pair',
                            basis='model deduction')],
                prediction='Equal duration d, independent tasks, initial capacity 1, releases 0 and r. Added capacity and advancing the second release to 0 have extra savings min(d,r).',
                rationale='Each isolated intervention can leave the other bottleneck binding.',
                counterevidence='Precedence can preclude overlap. Unequal duration changes the binding interval.',
                limitations='No setup, transfer costs, calendars or uncertainty. Application examples are hypothetical.',
                test='Compare joint and separate makespan reductions against exhaustive two-task optima.',
                graph_free=[c['domain'] for c in candidates],
                typed_order=[c['domain'] for c in sorted(candidates,key=lambda c:
                    ['compatible','unknown','incompatible'].index(c['check']['status']))],
                candidates=candidates)


def enumerate_optimum(a,b,r,capacity,ordered):
    # Independent of GRAPH implementation. A serial schedule fits within a+b+r.
    best = a+b+r
    for x,y in product(range(best-a+1),range(r,best-b+1)):
        if ordered and x+a>y:
            continue
        if capacity==1 and max(x,y)<min(x+a,y+b):
            continue
        best = min(best,max(x+a,y+b))
    return best


@lru_cache(None)
def optimum(a,b,r,capacity,ordered):
    from gffs.sched.spec import compile_spec, Invalid
    from gffs.sched.solve import solve
    from gffs.sched.verify import verify
    spec = dict(horizon=a+b+r,resource=dict(capacity=capacity),
                tasks=[dict(id='A',duration=a,demand=1),dict(id='B',duration=b,demand=1,release=r)],
                precedence=[['A','B']] if ordered else [])
    inst = compile_spec(spec)
    if isinstance(inst,Invalid):
        raise ValueError(inst.reason)
    answer = solve(inst,time_limit=5)
    if not answer.get('certified_optimal') or verify(inst,answer['starts'],answer['modes']):
        raise RuntimeError(answer)
    independent = enumerate_optimum(a,b,r,capacity,ordered)
    if answer['makespan']!=independent or max(answer['starts']['A']+a,answer['starts']['B']+b)!=independent:
        raise ValueError('Solver and independent verifier disagree')
    return independent


def grid():
    optimum.cache_clear()
    result = {}
    for arm in ['equal','precedence','longer_second','shorter_second']:
        rows = []
        for d,r in product(range(1,7),range(9)):
            b = {'equal':d,'precedence':d,'longer_second':d+1,'shorter_second':d-1}[arm]
            if b==0:
                continue
            base,cap,early,joint = [optimum(d,b,t,c,arm=='precedence')
                                    for t,c in [(r,1),(r,2),(0,1),(0,2)]]
            extra = cap+early-base-joint
            rows.append([d,b,r,base,cap,early,joint,extra,min(d,r)])
        result[arm] = dict(n=len(rows),violations=sum(x[-2]!=x[-1] for x in rows),rows=rows)
    return dict(columns=['duration_A','duration_B','release_B','base','capacity_only','early_only',
                         'joint','extra_savings','predicted_equal_independent'],
                unique_solves=optimum.cache_info().misses,results=result)


if __name__=='__main__':
    print(json.dumps(dict(proposal=compose(),evaluation=grid()),indent=1))
