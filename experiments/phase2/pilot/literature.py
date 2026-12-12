"""Inventory saved public arXiv HTML. Screen citation titles, do not count as reimplementations."""
import re
import json
import hashlib
import html
from pathlib import Path
import sys


def clean(s):
    return " ".join(html.unescape(re.sub('<[^>]*>', ' ', s)).split())


def screen(path):
    text=path.read_text()
    refs=[clean(i) for i in re.findall(r'<li [^>]*class="ltx_bibitem[^"]*"[^>]*>(.*?)</li>',text,re.S)]
    terms=['scideator','scimon','scimuse','researchagent','auto research with','alien space','aspire:','solvent:','idea-catalyst','graph2idea','researchbench']
    hits={term:[i+1 for i,r in enumerate(refs) if term in r.lower()] for term in terms}
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                title=clean(re.search('<title>(.*?)</title>',text,re.S)[1]), references=len(refs),
                mentions={t:h for t,h in hits.items() if h})


if __name__=='__main__':
    print(json.dumps({p.stem:screen(p) for p in sorted(map(Path,sys.argv[1:]))},indent=2))
