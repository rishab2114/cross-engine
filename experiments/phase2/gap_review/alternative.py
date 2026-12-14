import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/'experiments/phase2/idea_lab'))
from engine import Discovery
docs=json.load(open('docs.json'))
questions=json.load(open('questions.json'))
report=[]
for q in questions:
    d=Discovery(docs,q)
    paths=d.generate()
    report.append(dict(question=q,count=len(paths),top=[d.proposal(p) for p in paths[:2]]))
json.dump(report,open('alternative.json','w'),indent=2)
