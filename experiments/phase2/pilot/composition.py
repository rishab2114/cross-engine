"""Constructed E01 transfer, development only. No claim of source entailment."""
from itertools import combinations
from pathlib import Path
import json
import hashlib


def compose():
    folder = Path(__file__).resolve().parents[1]/'e01'
    mechanism = json.loads((folder/'mechanism.json').read_text())
    record = json.loads((folder/'source_record.json').read_text())
    title = record['title']
    spans = ['resource-constrained','general temporal constraints','calendars']
    nodes = []
    for item,phrase in zip(mechanism['elements'],spans,strict=True):
        start = title.index(phrase)
        nodes.append(dict(**item, work=record['openalex_id'],doi=record['doi'],
                          version=hashlib.sha256(title.encode()).hexdigest(), section='title',
                          span=[start,start+len(phrase)], evidence=phrase,
                          status='inferred operationalization'))
    ids = [n['id'] for n in nodes]
    edges = [dict(left=ids[0],right=ids[2],relation='requires',condition='A2'),
             dict(left=ids[1],right=ids[2],relation='complements',condition='A1')]
    candidates = []
    for size in (2,3):
        for group in combinations(ids,size):
            inside = [e for e in edges if e['left'] in group and e['right'] in group]
            candidates.append(dict(nodes=group,inferred_edges=inside))
    return dict(nodes=nodes, assumptions=mechanism['assumptions'], candidates=candidates,
                graph_free=list(range(len(candidates))),
                typed=sorted(range(len(candidates)),key=lambda i:-len(candidates[i]['inferred_edges'])),
                proposal=dict(candidate=3,status='speculative, prior art unresolved',
                    target='Maintenance during planned electricity outages',
                    mapping=dict(activities='repair tasks',capacity='crew slots',
                                 breaks='outage periods',maximum_lag='inspection deadline after repair starts'),
                    rationale='A fixed inspection deadline can force a repair to start after an outage.',
                    contradiction='Safety staffing may be required during the outage, violating A2.',
                    limitation='Calendar interruption may invalidate a partially completed repair.',
                    prediction='On some feasible schedules the joint delay exceeds the sum of isolated delays.',
                    test='Solve all four conditions on new feasible instances. Report the interaction and infeasibility separately.'))


if __name__=='__main__':
    print(json.dumps(compose(),indent=2))
