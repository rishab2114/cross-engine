# Development check after reading the papers, before running extraction

Revisit [S1](../atom_trials/RESOURCE_TRANSFER.md). Use manually delimited method sections, preserving local page and passage evidence. Compare the same patterns on abstract only and full method sections. Extract typed word vs sentence outputs, required features, preconditions and settings. Evaluate presence against this deliberately small in-sample checklist, report omissions and review false positives. The papers and patterns were chosen together. No independent benchmark.

- Chen and de Melo — joint word vectors, dictionary input, broad corpus definition assumption, CBOW window 8, three passes.
- Kenter and de Rijke — word inputs, labeled pairs, dimension flexibility, unseen-word handling, mean vectors, cosine and Euclidean distances, SVC, no external structured semantic knowledge in matched comparisons.
- GloVe — word output, co-occurrence input.
- SBERT — sentence output, MEAN pooling, batch size 16, SNLI.

Contrast the documented GloVe use, proposed joint vectors and sentence-level negative control. Check an executable subset of section 3.2.1 with a public vector fixture. Separate type compatibility, experimental controls, and measured benefit.
