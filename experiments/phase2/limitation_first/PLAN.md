# Before inspecting collisions · 14 December 2026

Question: Does a proposed change affect the target's identified failure mechanism, and can our evaluation expose that failure?

Target: Kenter and de Rijke §6 order limitation, reduced mean features in the preceding transfer. Evaluate only MRPC training and PAWS-Wiki labeled validation. Use the previous tokenizer. Find pairs with identical token multisets and distinct sequences. Report label counts, the best possible constant prediction on this subset and the share of the corpus in this subset. Do not infer that all differences are causal effects of order. No current test holdout, no classifier fitting.

Use symmetric reordering as a mathematical falsifier. Changing static vectors or adding positional vectors before mean pooling should leave features invariant. Compare with binding position to token before pooling, adjacent bigrams and ordered token pairs. Score natural collision pairs by similarity, predict higher for paraphrases. Report AUC with ties and paired 95% resampling intervals against adjacent bigrams if both labels occur. No tuning. A failure to respond to a required transformation is a reason to defer that specific expensive experiment, not to remove a proposal. Sensitivity alone cannot establish usefulness. Retain both benign reorderings and meaning-changing hard negatives.
