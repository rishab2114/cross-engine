"""Learning from checked world-state questions. An empty vocabulary is valid."""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path


def fingerprint(x):
    return hashlib.sha256(
        json.dumps(x, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def events(lines, resolve=True):
    previous = ()
    anchors = ()
    for i, text in lines:
        cleaned = re.sub(
            r"^(?:then|after that|following that|afterwards) ", "", text.strip().lower()
        )
        m = re.fullmatch(r"(\w+(?: and \w+)*) (.+?) the (\w+)(?: there)?[.]?", cleaned)
        if not m:
            yield (i, (), None, None, ())
            previous = ()
            anchors = ()
            continue
        who, phrase, what = m.groups()
        if who in ("he", "she", "they", "it"):
            if not previous or not resolve or (who == "they") != (len(previous) > 1):
                yield (i, (), phrase, what, ())
                continue
            actors = previous
            evidence = anchors + (i,)
        else:
            actors = tuple(who.split(" and "))
            previous = actors
            anchors = (i,)
            evidence = anchors
        yield i, actors, phrase, what, evidence


def query(text):
    text = text.strip().lower().rstrip("?")
    for mode, pattern in [
        ("where", r"where is (?:the )?(\w+)"),
        ("before", r"where was (?:the )?(\w+) before the (\w+)"),
        ("yes", r"is (\w+) in the (\w+)"),
        ("list", r"what is (\w+) carrying"),
    ]:
        m = re.fullmatch(pattern, text)
        if m:
            return (mode, *m.groups())
    return ("unknown", "")


def infer_feedback(lines, question, answer, known_places):
    # The teacher observes a state, not a verb label or a supporting line.
    mode, who, *target = query(question)
    ev = list(events(lines))
    if any(not x[1] for x in ev):
        return []
    seen = set()
    updates = []
    for _, actors, phrase, obj, _ in reversed(ev):
        if who not in actors:
            continue
        if mode == "where":
            if obj == answer:
                updates.append((phrase, "move"))
            break
        if mode == "yes":
            if obj == target[0] and answer in ("yes", "no"):
                updates.append((phrase, "move" if answer == "yes" else "exclude"))
            break
        if mode == "list" and obj not in seen and obj not in known_places:
            seen.add(obj)
            if obj in answer.split(","):
                updates.append((phrase, "take"))
            elif sum(who in a and z == obj for _, a, _, z, _ in ev) > 1:
                updates.append((phrase, "release"))
    return updates


class Memory:
    def __init__(self):
        self.counts = defaultdict(Counter)
        self.places = set()
        self.receipts = {}

    def observe(self, lines, question, answer, source):
        if source not in {"training", "checked"}:
            raise ValueError("requires external feedback")
        lines = list(lines)
        key = fingerprint(
            [
                [s.strip().casefold().rstrip(".") for _, s in lines],
                question.strip().casefold().rstrip("?"),
            ]
        )
        answer = answer.strip().lower()
        if not answer or answer == "unknown":
            raise ValueError("unverified answer")
        answers = self.receipts.setdefault(key, {})
        if answer in answers:
            return []
        if answers:
            raise ValueError(
                "conflicting answer to identical question; adjudicate before updating"
            )
        updates = infer_feedback(lines, question, answer, self.places)
        if query(question)[0] == "list":
            updates = [
                (w, a)
                for w, a in updates
                if self.lexicon().get(w) not in ("move", "exclude")
            ]
        updates = sorted(set(updates))
        answers[answer] = dict(source=source, updates=updates)
        for phrase, op in updates:
            self.counts[phrase][op] += 1
        if query(question)[0] == "where" and updates:
            self.places.add(answer)
        return updates

    def lexicon(self):
        return {
            p: next(iter(c))
            for p, c in self.counts.items()
            if len(c) == 1 and sum(c.values()) >= 2
        }

    def snapshot(self):
        return dict(
            version=1, places=sorted(self.places), receipts=deepcopy(self.receipts)
        )

    @classmethod
    def restore(cls, state):
        if state.get("version") != 1:
            raise ValueError("memory version")
        m = cls()
        m.places = set(state["places"])
        m.receipts = deepcopy(state["receipts"])
        for answers in m.receipts.values():
            for record in answers.values():
                for p, op in record["updates"]:
                    m.counts[p][op] += 1
        return m


def answer(lines, question, lexicon, carry=True, history=True, resolve=True):
    locations = {}
    excluded = {}
    owner = {}
    timeline = defaultdict(list)
    doubts = []

    def put(entity, place, trace):
        locations[entity] = (place, trace)
        if not history:
            timeline[entity].clear()
        if not timeline[entity] or timeline[entity][-1][0] != place:
            timeline[entity].append((place, trace))
        else:
            timeline[entity][-1] = (place, trace)

    for i, actors, phrase, obj, trace in events(lines, resolve):
        op = lexicon.get(phrase)
        if not actors or not op or (len(actors) > 1 and op in ("take", "release")):
            doubts.append((i, phrase, actors, obj))
            continue
        for actor in actors:
            if op == "move":
                excluded.pop(actor, None)
                put(actor, obj, trace)
                if carry:
                    for item, (person, taken) in owner.items():
                        if person == actor:
                            put(item, obj, taken + trace)
            elif op == "exclude":
                if actor in locations and locations[actor][0] != obj:
                    continue
                excluded[actor] = (obj, trace)
                locations.pop(actor, None)
                for item, (person, taken) in owner.items():
                    if person == actor:
                        locations.pop(item, None)
            elif op in ("take", "release"):
                if op == "release" and obj in owner and owner[obj][0] != actor:
                    doubts.append((i, phrase, actors, obj))
                    continue
                if op == "take":
                    owner[obj] = (actor, trace)
                else:
                    owner.pop(obj, None)
                if actor in locations:
                    place, support = locations[actor]
                    put(obj, place, trace + support)
                else:
                    locations.pop(obj, None)
    mode, who, *target = query(question)
    result = "unknown"
    proof = ()
    if mode == "where" and who in locations:
        result, proof = locations[who]
    elif mode == "yes":
        if who in locations:
            x, proof = locations[who]
            result = "yes" if x == target[0] else "no"
        elif who in excluded and excluded[who][0] == target[0]:
            result = "no"
            proof = excluded[who][1]
    elif mode == "before":
        steps = timeline[who]
        for j in range(len(steps) - 1, 0, -1):
            if steps[j][0] == target[0]:
                result, proof = steps[j - 1]
                proof += steps[j][1]
                break
    elif mode == "list":
        held = sorted(k for k, v in owner.items() if v[0] == who)
        result = ",".join(held) or "nothing"
        proof = tuple(i for item in held for i in owner[item][1])
    if mode == "unknown" or (
        mode == "list"
        and who not in locations
        and who not in {person for person, _ in owner.values()}
    ):
        result = "unknown"
        proof = ()
    if any(
        not people
        or who in people
        or who == obj
        or (who in owner and owner[who][0] in people)
        for _, _, people, obj in doubts
    ):
        result = "unknown"
        proof = ()
    return dict(
        answer=result,
        evidence=sorted(set(proof)),
        unresolved=[(i, p) for i, p, _, _ in doubts],
    )


def save(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, sort_keys=True, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("memory", type=Path)
    parser.add_argument("story", type=Path)
    parser.add_argument("--learn-to", type=Path)
    args = parser.parse_args()
    m = (
        Memory()
        if str(args.memory) == "-"
        else Memory.restore(json.loads(args.memory.read_text()))
    )
    data = json.loads(args.story.read_text())
    for row in data:
        lines = list(enumerate(row["sentences"], 1))
        q = row["question"]
        print(json.dumps(answer(lines, q, m.lexicon())))
        if args.learn_to and "checked_answer" in row:
            m.observe(lines, q, row["checked_answer"], "checked")
    if args.learn_to:
        save(args.learn_to, m.snapshot())


if __name__ == "__main__":
    main()
