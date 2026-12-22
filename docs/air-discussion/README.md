# Cross Engine and NTU AIR

## Can structured discovery improve what a research agent proposes and tests?

Cross Engine is a runnable research prototype for finding connections across sources, composing candidate ideas and evaluating proposals against measured outcomes. It can explore without a predefined question. The connection with AIR is the opportunity to evaluate the handoffs between literature discovery, hypothesis generation and experimentation, with researchers deciding which findings merit follow-up. [NTU AIR](https://www.ntu.edu.sg/gifts/research-and-innovation) · [Vibe Researching](https://arxiv.org/abs/2604.00945)

## Evidence from the prototype

- **Unprompted discovery.** On a historical triplet-recovery benchmark, Alien coherence recovered 59 later combinations in its filtered top 1,000. Cross Engine's graph-plus-factorization approach recovered 45. In 42 of those 45, all constituent pairs had appeared before. This measures recovery of later combinations within the supplied catalogue. [Historical results](https://github.com/rishab2114/cross-engine/tree/53adc4a01e71c41f6bfb149939ac9c485f45beef/experiments/phase2/discovery_benchmark/OPEN.md)
- **Executable proposals.** With the same Qwen2.5 1.5B model and rule language, Cross Engine and flat retrieval both retained the fixed rule on all 30 held-out cache and packing cases. A follow-up scored every rejected rule. Each incurred a higher total loss than the fixed rule. These tasks and a small model define the scope of the result. [Decision study](https://github.com/rishab2114/cross-engine/tree/53adc4a01e71c41f6bfb149939ac9c485f45beef/experiments/phase2/discovery_benchmark/decision)
- **Scientific evidence.** In the exploratory PubMed audit, supplying all annotated phrases still left 23 of 33 qualified claims unrecovered. Missing or incorrect ordered argument links affected 22 of those 23. This gives a concrete failure to test when an agent turns papers into premises. [Extraction audit](../../experiments/phase2/composition_recheck/atom_audit/assembly/binding/joint/README.md)

## Proposed joint pilot

Ask AIR to choose one fresh, executable problem in a domain its researchers can review. Use the same strong model, corpus, proposal count and execution budget to compare flat retrieval with Cross Engine's structured context. Add a fixed domain baseline. Freeze the cases and primary outcome before generation, and keep speculative proposals eligible. A reviewer checks the exact source evidence separately from the executable result. Document proposals that fail, measures of cost and cases where the evidence changes the interpretation.

A short technical discussion can establish whether this experiment fits AIR and who would own the task and independent review. The existing benchmark is available for inspection now. A short exploratory paper could follow once the comparison and reporting are complete. [Walkthrough](WALKTHROUGH.md)
