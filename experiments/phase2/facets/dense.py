"""Optional BGE view. One vector per unique facet text, zero for missing evidence."""
from hashlib import file_digest, sha256
from pathlib import Path

import numpy as np

from index import VIEWS, views, read_state


class Encoder:
    def __init__(self, model, tokenizer):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.hashes = [sha256(Path(p).read_bytes()).hexdigest() for p in (model,tokenizer)]
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = 3
        self.session = ort.InferenceSession(str(model),opt,providers=['CPUExecutionProvider'])
        self.tok = Tokenizer.from_file(str(tokenizer))
        self.tok.enable_truncation(max_length=512)
        self.tok.enable_padding()

    def encode(self,texts):
        result = []
        for i in range(0,len(texts),8):
            batch = self.tok.encode_batch(texts[i:i+8])
            inputs = {k:np.array([getattr(r,v) for r in batch],dtype=np.int64)
                      for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),
                                  ('token_type_ids','type_ids')]}
            x = self.session.run(None,inputs)[0][:,0,:]
            result.append(x/np.linalg.norm(x,axis=1,keepdims=True))
        return np.vstack(result)

    def build(self,papers,path):
        path = Path(path)
        state, hashes = read_state(path)
        docs, records = zip(*(views(p) for p in papers), strict=True)
        if list(records) != state['records']:
            raise ValueError('Dense input differs from saved paper order or content')
        texts = sorted({t for d in docs for t in d.values() if t.strip()},key=lambda t:(len(t),t))
        vec = self.encode(texts)
        ids = {s:i for i,s in enumerate(texts)}
        vec = np.vstack((vec,np.zeros_like(vec[:1])))
        data = {k:vec[[ids.get(d[k],-1) for d in docs]] for k in VIEWS}
        np.savez(Path(path)/'dense.npz',hashes=self.hashes,
                 index_hash=hashes['index.json'],**data)
        with (path/'dense.npz').open('rb') as fh:
            (path/'dense.sha256').write_text(file_digest(fh, 'sha256').hexdigest())

    def search(self,ix,path,text,facet,k,combine=False):
        if not text.strip():
            return []
        path = Path(path)
        state, hashes = read_state(path)
        if list(ix.records) != state['records']:
            raise ValueError('Search index differs from saved records')
        with (path/'dense.npz').open('rb') as fh:
            if file_digest(fh, 'sha256').hexdigest() != (path/'dense.sha256').read_text():
                raise ValueError('Dense index integrity failure')
            fh.seek(0)
            with np.load(fh, allow_pickle=False) as data:
                if data['hashes'].tolist()!=self.hashes or data['index_hash'].item()!=hashes['index.json']:
                    raise ValueError('Model or index changed')
                query = self.encode(['Represent this sentence for searching relevant passages: '+text])[0]
                scores = data[facet]@query
                if combine:
                    return ix.combined(data['paper']@query,scores,facet,k)
        return ix.hits(scores,facet,k)
