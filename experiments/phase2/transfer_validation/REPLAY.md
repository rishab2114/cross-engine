# Reproduction notes

Use Python 3.12, Poppler pdftotext 25.03.0, numpy 2.3.5, scipy 1.17.0, scikit-learn 1.8.0, gensim 4.4.0, smart-open 10.0.4 and wrapt 2.5.2. CPU only. Tests also need pytest. Use a fresh directory. Keep licensed inputs and extracted text local. No third-party PDF or benchmark rows bundled.

- Use the six open arXiv PDFs linked in the [report](README.md), named 1602.03837.pdf, 1706.03762.pdf, 1807.06209.pdf, 2004.04759.pdf, fairness.pdf and econometrics.pdf. Byte hashes in audit.json. Check hashes if versions change. The original four PDFs follow [these source records](../method_evidence/sources.json).
- Use history.bound from the [preceding automatic trial](../atom_trials/README.md). It can also be regenerated with the snippet below using the same CSFCube snapshot. Follow upstream CC BY-NC 4.0 conditions and source paper rights.
- Store [train](https://dl.fbaipublicfiles.com/senteval/senteval_data/msr_paraphrase_train.txt) and [test](https://dl.fbaipublicfiles.com/senteval/senteval_data/msr_paraphrase_test.txt) as train.tsv and test.tsv for research under the MSR corpus terms. Keep [WordNet](https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip) as wordnet.zip with its included license. Input fingerprints in transfer_results.json.

From this directory, using /tmp/cetv for the six new papers and transfer inputs and /tmp/cemethod for the earlier papers, run

```sh
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1
python inspect_methods.py /tmp/cetv/*.pdf > /tmp/cetv/private.jsonl
python audit.py /tmp/cetv > /tmp/cetv/audit.json
cmp audit.json /tmp/cetv/audit.json
python bridge.py /tmp/cemethod > /tmp/cetv/bridge.json
cmp bridge_results.json /tmp/cetv/bridge.json
PYTHONPATH=../atom_trials python - <<'PY'
from discover import historical, extract
import json
papers,_=historical('/tmp/csf/abstracts-csfcube-preds.jsonl')
with open('/tmp/cetv/history.bound','w') as f:
    for paper in papers:
        for row in extract(paper):
            print(json.dumps(row),file=f)
PY
python transfer.py /tmp/cetv /tmp/cetv/history.bound > /tmp/cetv/transfer.json
python -m pytest -q test_validation.py
```

A different PDF build or Poppler version can change extraction. The first-pass review intentionally fails closed when source passages do not match. Keep the legacy audit separate from the operational CLI. Floating point results may vary across platforms.
