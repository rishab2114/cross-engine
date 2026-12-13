"""Normalize local abstract records. Retain unique works and sentence offsets."""
import re
from compose import digest


def adapt(docs):
    records, skipped, seen = [], [], {}
    for d in sorted(docs,key=lambda x:(not x.get('doi'),x['id'])):
        title = re.sub(r'[^a-z0-9]', '', d['title'].lower())
        doi = re.sub(r'^https?://(?:dx\.)?doi.org/', '', (d.get('doi') or '').strip().lower())
        key = ('doi',doi) if doi else ('title',title)
        text = d['abstract'].strip()
        same_text = ('title_and_text',digest([title,text]))
        if same_text in seen:
            key = same_text
        if key in seen:
            skipped.append(dict(id=d['id'],possible_duplicate=seen[key],reason=key[0]))
            continue
        if not title or not text:
            raise ValueError('Missing title or text')
        seen[key] = seen[same_text] = d['id']
        for match in re.finditer(r'\S.*?(?:[.!?](?=\s)|$)', text, re.S):
            records.append(dict(id=d['id']+'@'+str(match.start()),work=d['id'],
                                scope='Unreviewed abstract sentence, verify population, measurement height and time.',
                                excerpt=match.group(),offset=match.start(),doi=doi,url=d.get('url'),
                                source_hash=digest(text)))
    return records, skipped
