"""Local exact similarity index. Inputs are public or otherwise authorized text."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

import numpy as np
from scipy.stats import rankdata
from scipy.sparse import save_npz, load_npz
from sklearn.feature_extraction.text import TfidfVectorizer

# Weak cues indicate a candidate span only. Labels supplied by an adapter take precedence.
CUES = dict(problem=r'aims?|objective|goal|problem|challenge|purpose|investigat\w*|examin\w*',
            method=r'using|methods?|models?|algorithms?|regression|estimat\w*|simulation|approach',
            finding=r'found|shows?|results?|suggest\w*|findings?|indicat\w*|demonstrat\w*',
            mechanism=r'through|because|via|driven by|leads? to|due to|mediated by',
            constraint=r'assum\w*|constraint\w*|limited to|subject to|requires?|only if',
            limitation=r'limitations?|however|cannot|unclear|remains? unknown',
            structure=r'equation\w*|linear|nonlinear|logistic|optimization|probability|variance|coefficient')
ROLES = {'objective_label':'problem','background_label':'background',
         'method_label':'method','result_label':'finding'}
VIEWS = ['paper','concept','context','background',*CUES]
OPTIONS = dict(stop_words='english',ngram_range=(1,2),sublinear_tf=True,dtype=np.float32)


def views(paper):
    abstract = paper['abstract']
    sentences = abstract if isinstance(abstract,list) else re.split(r'(?<=[.!?])\s+',abstract.strip())
    labels = paper.get('pred_labels')
    if labels is not None and len(labels)!=len(sentences):
        raise ValueError('Unaligned sentence roles')
    spans = defaultdict(list)
    for i,s in enumerate(sentences):
        for key,regex in CUES.items():
            if labels is not None and key in ROLES.values():
                continue
            if re.search(r'\b(?:'+regex+r')\b',s,re.I):
                spans[key].append(i)
        if labels is not None and labels[i] in ROLES:
            spans[ROLES[labels[i]]].append(i)
    spans['background'] = sorted(set(spans['background']+spans['problem']))
    spans['context'] = sorted({j for i in spans['method']+spans['finding']
                               for j in (i-1,i,i+1) if 0<=j<len(sentences)})
    text = {k:' '.join(sentences[i] for i in spans[k]) for k in VIEWS}
    text['concept'] = ' '.join([paper['title'],*paper.get('keywords',[])])
    text['paper'] = paper['title']+' '+' '.join(sentences)
    record = dict(id=str(paper['id']),title=paper['title'],sentences=sentences,
                  keywords=paper.get('keywords',[]),spans=dict(spans),
                  roles='predicted' if labels is not None else 'cue',
                  hash=sha256(json.dumps(paper,sort_keys=True).encode()).hexdigest())
    return text,record


def fuse(paper,facet):
    return sum(1/(60+rankdata(-s)) for s in (paper,facet))


def fingerprint(data):
    return sha256(data).hexdigest()


def checked_bytes(path, expected):
    data = path.read_bytes()
    if fingerprint(data) != expected:
        raise ValueError(f'Index integrity failure for {path.name}')
    return data


def read_state(path):
    manifest = path / 'manifest.json'
    if not manifest.is_file():
        raise ValueError('Missing index manifest. Rebuild in a new directory.')
    spec = json.loads(manifest.read_bytes())
    if spec.get('format') != 2 or spec.get('options') != json.loads(json.dumps(OPTIONS, default=str)):
        raise ValueError('Unsupported index configuration. Rebuild in a new directory.')
    hashes = spec['hashes']
    return json.loads(checked_bytes(path/'index.json', hashes['index.json'])), hashes


class Index:
    def __init__(self,papers):
        docs,self.records = zip(*(views(p) for p in papers),strict=True)
        self.ids = [r['id'] for r in self.records]
        if len(set(self.ids))!=len(self.ids):
            raise ValueError('Duplicate work IDs')
        self.vectorizer = TfidfVectorizer(**OPTIONS).fit([d['paper'] + ' ' + ' '.join(r['keywords'])
                                                        for d, r in zip(docs, self.records, strict=True)])
        self.matrices = {k:self.vectorizer.transform([d[k] for d in docs]) for k in VIEWS}

    def save(self,path):
        path = Path(path)
        path.mkdir(parents=True,exist_ok=False)
        for k,m in self.matrices.items():
            save_npz(path/(k+'.npz'),m)
        (path/'index.json').write_text(json.dumps(dict(records=self.records,
            vocabulary={k:int(v) for k,v in self.vectorizer.vocabulary_.items()},
            idf=self.vectorizer.idf_.tolist())))

        files = ['index.json', *(k+'.npz' for k in VIEWS)]
        hashes = {name: fingerprint((path/name).read_bytes()) for name in files}
        (path/'manifest.json').write_text(json.dumps(
            dict(format=2, options=OPTIONS, hashes=hashes), default=str, sort_keys=True))

    @classmethod
    def load(cls,path):
        path = Path(path)
        state, hashes = read_state(path)
        obj = cls.__new__(cls)
        obj.records = state['records']
        obj.ids = [r['id'] for r in obj.records]
        obj.vectorizer = TfidfVectorizer(**OPTIONS,vocabulary=state['vocabulary'])
        obj.vectorizer.idf_ = np.array(state['idf'],dtype=np.float32)
        obj.matrices = {}
        for k in VIEWS:
            name = k+'.npz'
            matrix = load_npz(BytesIO(checked_bytes(path/name, hashes[name])))
            if matrix.shape != (len(obj.ids), len(state['vocabulary'])):
                raise ValueError(f'Index integrity failure for {name} shape')
            obj.matrices[k] = matrix
        return obj

    def search(self,text,facet,k=5,combine=False):
        q = self.vectorizer.transform([text])
        scores = (self.matrices[facet]@q.T).toarray().ravel()
        if combine:
            paper = (self.matrices['paper']@q.T).toarray().ravel()
            return self.combined(paper,scores,facet,k)
        return self.hits(scores,facet,k)

    def combined(self,paper,scores,facet,k):
        if facet=='paper':
            raise ValueError("Choose a specific facet to combine with paper")
        merged = fuse(paper,scores)
        merged[(paper<=0)&(scores<=0)] = 0
        hits = self.hits(merged,facet,k)
        for hit in hits:
            i = self.ids.index(hit['id'])
            hit.update(paper_cosine=float(paper[i]),facet_cosine=float(scores[i]),ranking='rrf60')
        return hits

    def hits(self,scores,facet,k):
        if k < 1:
            raise ValueError("Expected positive k")
        chosen = sorted(np.flatnonzero(scores>0),key=lambda i:(-scores[i],self.ids[i]))[:k]
        hits = []
        for i in chosen:
            r = self.records[i]
            positions = r['spans'][facet]
            if facet=='paper':
                positions = list(range(len(r['sentences'])))
            hits.append(dict(id=r['id'],title=r['title'],score=float(scores[i]),facet=facet,
                             source_hash=r['hash'],roles=r['roles'],positions=positions,
                             passages=[r['sentences'][j] for j in positions],
                             keywords=r['keywords'] if facet=='concept' else []))
        return hits
