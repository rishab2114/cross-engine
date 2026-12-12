"""Development-only retrieval. Run with model, tokenizer and a local cache directory."""
import hashlib
import json
from pathlib import Path
import re
import resource
import sys
import time

import numpy as np
import onnxruntime as ort
from rank_bm25 import BM25Okapi
from scipy.stats import rankdata
from sklearn.feature_extraction.text import TfidfVectorizer
from tokenizers import Tokenizer


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(model, tokenizer, cache):
    started = time.monotonic()
    cache.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parents[3]/"data/units_v2_selection.json"
    units = json.loads(source.read_text())["positives"]
    papers = [u["paper"] for u in units]
    n = len(papers)
    assert n == len(set(p["id"] for p in papers)) == 77
    queries = [u['a']+' '+u['b'] for u in units]
    titles = [p['title'] for p in papers]
    abstracts = [p['abstract'] for p in papers]
    passages, atoms, owners, records = [], [], [], []
    for j, text in enumerate(abstracts):
        spans = list(re.finditer(r'\S.*?(?:[.!?](?=\s)|$)', text, re.S))
        for i, match in enumerate(spans):
            owners.append(j)
            start, end = spans[max(0,i-1)].start(), spans[min(len(spans)-1,i+1)].end()
            passages.append(text[start:end])
            atoms.append(match.group())
            cues = dict(method=r'using|model|algorithm|regression|estimate|simulation',
                        purpose=r'aim|objective|investigate|examine|purpose',
                        mechanism=r'through|because|via|driven by|leads to|due to',
                        finding=r'found|show|results|suggest|find|indicate')
            labels = [k for k,v in cues.items() if re.search(r'\b('+v+r')\b',match.group(),re.I)]
            records.append(dict(work=papers[j]['id'], version=hashlib.sha256(text.encode()).hexdigest(),
                                section='abstract', context=[start,end], span=match.span(),
                                inferred_facets=labels))
    manifest = dict(source=sha(source),model=sha(model),tokenizer=sha(tokenizer),
                    runtime=ort.__version__,pool='CLS-L2-512-v1')
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 3
    session = ort.InferenceSession(str(model),opt,providers=['CPUExecutionProvider'])
    tok = Tokenizer.from_file(str(tokenizer))
    tok.enable_truncation(max_length=512)
    tok.enable_padding()
    timings = {}
    def encode(name, texts):
        t = time.monotonic()
        key = hashlib.sha256(json.dumps([manifest,texts],sort_keys=True).encode()).hexdigest()
        dest = cache/(key+'.npy')
        if dest.exists():
            return np.load(dest,allow_pickle=False)
        vectors = []
        for i in range(0,len(texts),8):
            tokens = tok.encode_batch(texts[i:i+8])
            inputs = {k:np.array([getattr(a, attr) for a in tokens],dtype=np.int64)
                      for k,attr in [('input_ids','ids'),('attention_mask','attention_mask'),
                                     ('token_type_ids','type_ids')]}
            x = session.run(None,inputs)[0][:,0,:]
            vectors.append(x/np.linalg.norm(x,axis=1,keepdims=True))
        result = np.vstack(vectors)
        np.save(dest,result)
        timings[name] = time.monotonic()-t
        return result
    q = encode("queries",["Represent this sentence for searching relevant passages: "+s for s in queries])
    tf = TfidfVectorizer(stop_words='english').fit(titles+abstracts)
    scores = {"tfidf":(tf.transform(queries)@tf.transform(abstracts).T).toarray()}
    tokenize = lambda t: re.findall(r'\w+',t.lower())
    bm = BM25Okapi(list(map(tokenize,abstracts)))
    scores['bm25'] = np.stack([bm.get_scores(tokenize(t)) for t in queries])
    combined = [a+' '+b for a,b in zip(titles,abstracts)]
    lex = TfidfVectorizer(stop_words='english').fit(combined)
    scores['tfidf_paper'] = (lex.transform(queries) @ lex.transform(combined).T).toarray()
    bm_paper = BM25Okapi(list(map(tokenize,combined)))
    scores['bm25_paper'] = np.stack([bm_paper.get_scores(tokenize(t)) for t in queries])
    for name,texts in [('title',titles),('abstract',abstracts),('paper',combined)]:
        scores[name] = q @ encode(name,texts).T
    owners = np.array(owners)
    for name,texts in [('context',passages),('sentence',atoms)]:
        sim = q @ encode(name,texts).T
        scores[name] = np.column_stack([sim[:,owners==i].max(axis=1) for i in range(n)])
    for label in ['purpose','method','mechanism','finding']:
        mask = np.array([label in r['inferred_facets'] for r in records])
        scores[label] = np.column_stack([sim[:,mask & (owners==i)].max(axis=1)
            if (mask & (owners==i)).any() else scores['abstract'][:,i] for i in range(n)])
    for a,b in [('bm25','context'),('abstract','mechanism')]:
        scores[a+'+'+b] = rankdata(scores[a],axis=1)+rankdata(scores[b],axis=1)
    def measure(matrix):
        metrics = []
        for i,row in enumerate(matrix):
            ranks = np.arange(1+sum(row>row[i]),1+sum(row>=row[i]))
            metrics.append([(1/ranks).mean(),(ranks<=5).mean(),(1/np.log2(1+ranks)).mean()])
        return np.array(metrics)
    rng = np.random.default_rng(20261212)
    keys,idx = np.unique(queries,return_inverse=True)
    w = rng.multinomial(len(keys), np.ones(len(keys))/len(keys),size=10000)[:,idx]
    base = measure(scores['tfidf'])
    results = {}
    matched = measure(scores['bm25_paper'])
    for name,arr in scores.items():
        m = measure(arr)
        delta = m[:,0]-base[:,0]
        results[name] = dict(mrr=m[:,0].mean(),recall5=m[:,1].mean(),ndcg=m[:,2].mean(),
                             ci_vs_bm25_paper=np.percentile((w@(m[:,0]-matched[:,0]))/w.sum(axis=1),[2.5,97.5]).tolist(),
                             ci_vs_tfidf=np.percentile((w@delta)/w.sum(axis=1),[2.5,97.5]).tolist())
    print(json.dumps(dict(manifest=manifest,queries=n,clusters=len(keys),metrics=results,
          encode_seconds=timings,total_seconds=time.monotonic()-started,
          peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,spans=records),indent=2))


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
