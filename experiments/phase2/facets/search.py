"""Build from selection papers or authorized JSONL. Print matches and span provenance."""
import argparse
import json
from pathlib import Path
from index import Index, VIEWS


def main():
    p = argparse.ArgumentParser()
    p.add_argument('action',choices=['build','search'])
    p.add_argument('folder',type=Path)
    p.add_argument('--input',type=Path)
    p.add_argument('--query')
    p.add_argument('--combine',action='store_true')
    p.add_argument('--facet',choices=VIEWS,default='paper')
    p.add_argument('--dense',nargs=2,metavar=('BGE_ONNX','TOKENIZER_JSON'))
    p.add_argument('-k',type=int,default=5)
    a = p.parse_args()
    if a.dense:
        from dense import Encoder
        encoder = Encoder(*a.dense)
    if a.action=='build':
        if a.input:
            papers = [json.loads(line) for line in a.input.open() if line.strip()]
        else:
            source = Path(__file__).resolve().parents[3]/'data/units_v2_selection.json'
            papers = [u['paper'] for u in json.loads(source.read_text())['positives']]
        ix = Index(papers)
        ix.save(a.folder)
        if a.dense:
            encoder.build(papers,a.folder)
        print(json.dumps(dict(n=len(papers),dense=bool(a.dense),
                              lexical_coverage={k:int((m.getnnz(axis=1)>0).sum()) for k,m in ix.matrices.items()}),indent=2))
    else:
        if not a.query or a.k<1:
            p.error('Supply --query and positive -k')
        ix = Index.load(a.folder)
        hits = (encoder.search(ix,a.folder,a.query,a.facet,a.k,a.combine) if a.dense
                else ix.search(a.query,a.facet,a.k,a.combine))
        print(json.dumps(hits,indent=2))


if __name__=='__main__':
    main()
