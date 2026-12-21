# Learning everyday events from checked answers

The first M1 learning experiment asks whether a system can select useful examples, learn the effect of a phrase and apply it in a longer story. See [the initial plan](PLAN.md). The active comparison, alias stress test and eight informal probes are exploratory extensions. No changes to default extraction, scientific experiments or corpus.

## What develops

The lexicon starts empty. Python rules supply the English syntax, question types, state transitions (move, exclude a location, take, release), object tracking, history and recent referent. The learner scans training stories for unresolved phrases relevant to a question, then uses a checked answer to infer candidate operations. Two different story/question records must support a mapping. Disagreement suspends a mapping. Replay checks earlier lessons when mappings change. The learner trusts the supplied labels. No prediction becomes a training label. Snapshot copies isolate rollback from subsequent feedback.

## Results

[English bAbI 1k](https://arxiv.org/abs/1502.05698) is synthetic. Training tasks 1, 8 and 9 supplied 3,000 available answers. Tests 1, 2, 3, 6, 9, 11, 12 and 13 supplied 1,000 questions each. Two story/question prefixes recurred from training. All 7,998 remaining answers were correct with full training. Templates and entities repeat, and the developer knew the tasks. Counts are questions, not independent stories.

|Variant|Exact answers / 8,000|
|---|---:|
|Empty vocabulary|0|
|Last mentioned place using learned place names|4,977|
|Full training|8,000|
|Without carrying objects between places|6,737|
|Without history|7,000|
|Without pronoun resolution|6,000|
|First 10, 16 and 7 answers respectively|1,671|
|Random, same budgets, seed 73|3,410|
|Selected, same budgets, 16 phrases|8,000|

The active run determined the label budgets. It can scan more unlabelled examples than sequential learning. One order and one random seed give limited evidence for savings. Support annotations are reserved for scoring. Only 7,209 evidence sets matched exactly. All 791 differences occurred on temporal task 3. A pickup and a later release can imply the same previous location. The same interpreter recovered all answers from its own evidence and 7,209 from reference evidence. Independent checking of justifications remains open.

Seed 213 replaced action phrases with opaque tokens in the same stories. With 33 additional checked answers the score went from 0 to 8,000, retaining 8,000 original answers. A simulated conflicting observation suspended one alias. The initial rollback check failed because snapshots shared mutable history. Deep copies fixed this and the regression suite passed. The active rerun matched saved files byte for byte.

## Outside the template

Eight authored probes scored 4/8 before and 5/8 after two examples of “headed to” using different people and places. These labels assume arrival, which ordinary English does not guarantee. Keep this convention out of production. Remaining errors include “town square”, passive pickup and an unjustified choice of Mira over Priya. Test intention vs completion, competing referents and multiword spans next on independently authored stories. The system cannot yet learn new operations, syntax or causal laws.

## Reproduce

Use Python 3.12 in this directory. New output paths are required. The lesson demo and probes run without downloads. Expected probe outputs are stress.jsonl and repaired.jsonl.

```sh
python everyday.py - lessons.json --learn-to demo.json
python everyday.py final/memory.json stress.json
python everyday.py final/memory.json repair.json --learn-to repaired.json
python everyday.py repaired.json stress.json
python -m pytest -q test_everyday.py
```

For the benchmark, obtain the original archive under its applicable terms. Only pytest requires a separate Python dependency. Compare generated receipts against full/results.json, final/ and transfer.json. The archive and raw benchmark stories are excluded.

```sh
set -e
curl -fL https://s3.amazonaws.com/text-datasets/babi_tasks_1-20_v1-2.tar.gz -o tasks.tgz
echo '84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c  tasks.tgz' | sha256sum -c -
mkdir data
tar -xzf tasks.tgz --strip-components=2 -C data tasks_1-20_v1-2/en
cp data/qa8_lists-sets_train.txt data/lists.txt
python experiment.py data rerun-full
python learn.py data rerun-active
python transfer.py data rerun-active/memory.json rerun-transfer.json
diff -r final rerun-active
diff full/results.json rerun-full/results.json
diff transfer.json rerun-transfer.json
```
