"""Joint token and edge learning with a conditional source pointer decoder."""

import torch
import torch.nn.functional as F
from learner import frames, reference, spans
from torch import nn

A, P, Q = "factor", "association", "qualifier"
types = (A, P, Q)
roles = ("arg0", "arg1", "modifier")


def tags(items, n):
    y = torch.zeros(n, 3, dtype=torch.long)
    for k, a, b in sorted(items):
        if k in types:
            j = types.index(k)
            y[a:b, j] = 2
            y[a, j] = 1
    return y


def unpack(y):
    out = []
    for j, k in enumerate(types):
        for i, v in enumerate(y[:, j]):
            if v == 1 or (v == 2 and (i == 0 or y[i - 1, j] == 0)):
                out.append((k, i, i + 1))
            elif v == 2:
                out[-1] = (k, out[-1][1], i + 1)
    return sorted(out)


class Joint(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.LayerNorm(288), nn.Dropout(0.15), nn.Linear(288, 64), nn.GELU()
        )
        self.tag = nn.Linear(64, 9)
        self.span = nn.Linear(128, 48)
        self.edge = nn.Sequential(
            nn.Linear(48 * 3 + 2, 64), nn.GELU(), nn.Linear(64, 3)
        )
        self.step = nn.GRUCell(48, 48)
        self.pointer = nn.ModuleList([nn.Linear(48, 48) for _ in range(3)])

    def encode(self, x):
        pad = F.pad(torch.as_tensor(x), (0, 0, 1, 1))
        h = self.encoder(torch.cat([pad[:-2], pad[1:-1], pad[2:]], 1))
        return h, self.tag(h).view(-1, 3, 3)

    def graph(self, h, items):
        i = torch.tensor([a for _, a, b in items], dtype=torch.long)
        j = torch.tensor([b - 1 for _, a, b in items], dtype=torch.long)
        v = torch.tanh(self.span(torch.cat([h[i], h[j]], 1)))
        l = v[:, None].expand(-1, len(i), -1)
        r = l.transpose(0, 1)
        dist = (i[None] - i[:, None]).float().unsqueeze(-1)
        z = self.edge(
            torch.cat([l, r, l * r, dist.sign(), dist.abs().clamp(max=20) / 10], 2)
        )
        return v, z

    def choices(self, v, state, z, items, path):
        t = len(path) - 1
        ids = [
            i
            for i, e in enumerate(items)
            if e[0] == (P if t == 0 else A) and i not in path
        ]
        if not ids:
            return [], None
        bias = z[ids, path[0], 2] if t == 0 else z[path[1], ids, t - 1]
        return ids, bias + (v[ids] @ self.pointer[t](state)) / 6

    def loss(self, d, x):
        items = sorted(set(s for s in spans(d) if s[0] in types))
        h, b = self.encode(x)
        loss = F.cross_entropy(
            b.flatten(0, 1),
            tags(items, len(x)).flatten(),
            weight=torch.tensor([1.0, 2.0, 1.5]),
        )
        ref = reference(d)
        v, z = self.graph(h, items)
        pairs = [
            (i, j, t)
            for i, p in enumerate(items)
            if p[0] == P
            for j, e in enumerate(items)
            for t in range(3)
            if e[0] == (Q if t == 2 else A)
        ]
        if pairs:
            target = torch.tensor(
                [float((items[i], items[j], roles[t]) in ref) for i, j, t in pairs]
            )
            loss = loss + F.binary_cross_entropy_with_logits(
                z[tuple(zip(*pairs))], target
            )
        pointers = []
        for a, p, b, q in sorted(frames(ref)["qualified"]):
            path = [items.index(q)]
            state = v[path[0]]
            for next_item in (p, a, b):
                ids, s = self.choices(v, state, z, items, path)
                idx = items.index(next_item)
                pointers.append(-s.log_softmax(0)[ids.index(idx)])
                path.append(idx)
                state = self.step(v[idx], state)
        return loss + (0.3 * torch.stack(pointers).mean() if pointers else 0)

    @torch.no_grad()
    def decode(self, x, items=None):
        h, b = self.encode(x)
        if items is None:
            items = unpack(b.argmax(-1).numpy())
        items = sorted(set(e for e in items if e[0] in types))
        v, z = self.graph(h, items)
        edges = {
            (p, e, roles[t])
            for i, p in enumerate(items)
            if p[0] == P
            for j, e in enumerate(items)
            for t in range(3)
            if e[0] == (Q if t == 2 else A) and z[i, j, t] > 0
        }
        generated = set()
        for i, q in enumerate(items):
            if q[0] != Q:
                continue
            path = [i]
            state = v[i]
            for _ in range(3):
                ids, s = self.choices(v, state, z, items, path)
                if not ids:
                    break
                j = ids[int(s.argmax())]
                path.append(j)
                state = self.step(v[j], state)
            if len(path) == 4:
                q, p, a, b = [items[j] for j in path]
                generated.add((a, p, b, q))
        return set(items), edges, generated
