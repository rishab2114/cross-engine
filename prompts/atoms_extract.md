You are extracting a few "idea atoms" from paper abstracts for a research study. Use only the text given. Do not search the web and do not read other files.

For each paper below, list up to 3 atoms. Each atom has:
- "type": one of "purpose" (the problem or goal), "mechanism" (how or why an effect arises, as the abstract states it), "method" (the technique, model or data approach used).
- "span": a verbatim excerpt of at most 40 words copied exactly from that paper's abstract that supports the atom. Do not paraphrase, join separate sentences or change any character.
- "label": a short canonical phrase of at most 8 words naming the atom, in your own words.

Rules:
- Only include a "mechanism" if the abstract actually states a causal or explanatory process. If it does not, include no mechanism for that paper. An empty "atoms" list is allowed.
- Do not add anything the abstract does not say. Do not guess missing details.
- Give each atom a different span where possible.

Papers:
{items}

Write only a JSON object: {{"items": [{{"id": "<paper id exactly as given>", "atoms": [{{"type": "...", "span": "...", "label": "..."}}]}}]}}
One entry per paper, in the order given.
