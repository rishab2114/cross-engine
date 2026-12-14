"""Generate before evaluating. Neither compatibility nor a limitation is required."""

import random
import numpy as np


def generate(lib, question, graph, operators, width, size, seed):
    if width < 1:
        raise ValueError("width must be positive")
    if len(lib.atoms) < 2:
        raise ValueError("composition needs at least two distinct atoms")
    size = min(3, len(lib.atoms)) if size is None else size
    if not 2 <= size <= len(lib.atoms):
        raise ValueError("size must be between two and the number of atoms")
    rng = random.Random(seed)
    relevance = (lib.X @ lib.v.transform([question]).T).toarray().ravel()
    candidates = []
    query_overlap = bool(relevance.any())

    def emit(op, roles, path, score):
        candidates.append(
            dict(
                operator=op,
                sampling_seed=seed,
                query_overlap=query_overlap,
                scoring=("shared_sampling" if op in ("transfer", "serendipity")
                         else "relevance_plus_adjacent_cosine" if graph else "relevance"),
                roles=roles,
                path=path,
                rank_score=score,
                links=[lib.bridge(i, j) for i, j in zip(path, path[1:])],
                source_count=len({lib.atoms[i]["work"] for i in path}),
            )
        )

    # Preserve distinct strategies. A missing role can never silence the open routes.
    for op, roles in operators.items():
        if len(roles) != size:
            continue
        paths = [(0.0, [])]
        for role in roles:
            pool = np.array(lib.roles.get(role, []), dtype=int)
            if not len(pool):
                paths = []
                break
            extensions = []
            for score, path in paths:
                values = relevance[pool].copy()
                if graph and path:
                    values += (lib.X[pool] @ lib.X[path[-1]].T).toarray().ravel()
                # Prefer different works, allow several ideas from one paper.
                used = {lib.owner[i] for i in path}
                order = np.lexsort((-values, np.isin(lib.owner[pool], list(used))))
                added = 0
                for j in order:
                    i = int(pool[j])
                    if i in path:
                        continue
                    extensions.append((score + float(values[j]), path + [i]))
                    added += 1
                    if added == width:
                        break
            paths = sorted(extensions, key=lambda p: -p[0])[:width]
        for score, path in paths:
            emit(op, roles, path, score)

    # Independent sampling gives every atom a chance, including unclassified,
    # negative, and zero-overlap observations. No gate on query vocabulary.
    universe = list(range(len(lib.atoms)))
    order = np.argsort(-relevance, kind="stable").tolist()
    for op in ("transfer", "serendipity"):
        seen = set()
        for j in range(width):
            if op == "transfer":
                anchor = order[j % len(order)]
                rest = rng.sample(universe, size)
                path = [anchor] + [i for i in rest if i != anchor][: size - 1]
            else:
                path = rng.sample(universe, size)
            if tuple(path) in seen:
                continue
            seen.add(tuple(path))
            emit(
                op,
                ["source"] + ["intermediary"] * (size - 2) + ["target"],
                path,
                float(relevance[path].sum()),
            )
    return candidates
