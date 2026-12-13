# Asking Cross Engine what to build next

**Question** — How can Cross Engine generate diverse scientific hypotheses with stronger evidence grounding?

The engine selected a general discussion about generating hypotheses, designing experiments and validating results as its top typed path. It even classified a description of traditional research practice as a finding. This is a role error. Its strongest development lead in my manual review came from path 13. Selecting it after inspection cannot be counted as a top-one success.

## Evidence for a development experiment

|Sentence index in local atom file|Source|What the excerpt contributes|
|---|---|---|
|95|[Mao, Evidence-Based Scientific Question Discovery](https://scispace.com/papers/evidence-based-scientific-question-discovery-a-framework-9w06rm5razzc)|Preserve provenance, type conflicts, separate priority and executability.|
|69|[Omiyi, Resolving Contradictions by Acquisition](https://scispace.com/papers/resolving-contradictions-by-acquisition-a-constraint-driven-x7kafnzcw2i0)|Evidence can disagree.|
|60|[Omiyi, An Epistemic Architecture](https://scispace.com/papers/an-epistemic-architecture-for-scientific-knowledge-synthesis-uts86ql90gpq)|Make the criteria for accepting a finding explicit.|

The engine called this substitution. Its actual edges were shared terms around evidence and contradictions. Two papers have the same listed author. Neither edge proves substitutability or independence. These are provider metadata and truncated abstract leads. [Prior-art search](prior.json) returned two of the same papers, a scoped claim representation, and CIBER for supporting and refuting evidence. The approach has clear precedents. This search cannot establish originality.

## Human interpretation and test

Try an evidence check that asks for the missing comparison condition instead of automatically treating opposite signs as a dispute. Keep all claims and hypotheses available. Example — a latency reduction with warm caches and a slowdown at startup may both be true. Ask whether startup was included before comparing.

I wrote [an executable check](adjudicate.py) for structured inputs. [Eleven constructed cases](challenge.json) yielded eight naive conflict flags using outcome and opposite direction. Only one was intended to be comparable. The scoped check returned the expected status in all eleven, by construction. It does not convert units, infer comparable populations, or detect shared data. Different work IDs alone are insufficient for independence. The program does not infer these fields from arbitrary text.

**Next falsification test** — freeze independently annotated pairs including genuine disagreements, paraphrased conditions, convertible units, duplicate cohorts and missing context. Compare signed matching, scope checking and scope checking with one additional passage per pair. Give all systems the same passage budget. Measure false conflicts, missed conflicts, abstentions, verification time and proposal diversity separately. Reject the change if lower false alarms are bought by missing real conflicts or abstaining on most pairs.
