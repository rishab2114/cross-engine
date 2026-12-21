import random
import sys
from pathlib import Path

import torch
from phrases import corpus

from joint import Joint, types, frames, reference, spans


def data(p):
    return list(corpus(Path(p), Path("../scope/vectors")))


def train(seed):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    rng = random.Random(seed)
    ds = data("../../train.json")
    val = data("../val.json")
    net = Joint()
    opt = torch.optim.AdamW(net.parameters(), lr=0.003)
    best = -1
    for epoch in range(12):
        rng.shuffle(ds)
        net.train()
        for start in range(0, len(ds), 8):
            opt.zero_grad()
            loss = torch.stack(
                [net.loss(d, x) for d, _, x in ds[start : start + 8]]
            ).mean()
            loss.backward()
            opt.step()
        net.eval()
        tp = n = 0
        for d, _, x in val:
            items, e, g = net.decode(x)
            for pred, gold in [
                (items, set(spans(d))),
                (frames(e)["qualified"], frames(reference(d))["qualified"]),
                (g, frames(reference(d))["qualified"]),
            ]:
                pred = {i for i in pred if len(i) == 4 or i[0] in types}
                gold = {i for i in gold if len(i) == 4 or i[0] in types}
                tp += len(pred & gold)
                n += len(pred) + len(gold)
        print(seed, epoch, tp, n, flush=True)
        if 2 * tp / max(n, 1) > best:
            best = 2 * tp / max(n, 1)
            torch.save(net.state_dict(), f"{seed}.pt")


if __name__ == "__main__":
    for seed in map(int, sys.argv[1:]):
        train(seed)
