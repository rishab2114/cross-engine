"""Constructed diagnostics, authored before inspection of the actual parser outputs."""
from extract import extract

CASES = [
    ("Cooling reduces demand.", ("cooling",-1,"demand")),
    ("Demand was reduced by cooling.", ("cooling",-1,"demand")),
    ("Higher traffic increases congestion.", ("high traffic",1,"congestion")),
    ("Shading may reduce temperature.", None),
    ("Shading did not reduce temperature.", None),
    ("Researchers found no evidence that shading reduces temperature.",None),
    ("The tool generates hypotheses.",("tool",0,"hypothesis")),
    ("The model evaluates hypotheses.",("model",0,"hypothesis")),
    ("Energy demand decreases as insulation improves.",None),
    ("If cooling reduces demand, costs will fall.",None),
    ("Cooling reduces peak demand in summer.",("cooling",-1,"peak demand")),
    ("We measured heat exposure.",("Diagnostic",0,"heat exposure")),
    ("The authors speculate that heat increases demand.",None),
    ("Heat increases demand but does not increase supply.",("heat",1,"demand")),
    ("The model failed to generate predictions.",None),
    ("Does warming increase demand?",None),
]


def evaluate(nlp):
    results = []
    for text,expected in CASES:
        row = dict(id='dev',title='Diagnostic',url=None,abstract=text)
        pred = [(a["source"],a["sign"],a["target"]) for a in extract(row,nlp(text)) if not a['flags']]
        results.append(dict(text=text,expected=expected,actual=pred,match=pred==([expected] if expected else [])))
    return dict(correct=sum(x['match'] for x in results),total=len(results),cases=results)


if __name__=='__main__':
    import json
    import spacy
    print(json.dumps(evaluate(spacy.load('en_core_web_sm')),indent=2))
