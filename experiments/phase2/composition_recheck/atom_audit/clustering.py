"""Adapted from Alien cluster_atoms.py at a55d660. See LICENSE.alien."""

import numpy as np
from sklearn.cluster import HDBSCAN
from sklearn.preprocessing import normalize
from umap import UMAP


def _reduce_umap(
    embeddings: np.ndarray, n_neighbors: int, n_components: int, min_dist: float = 0.0
) -> np.ndarray:
    """Reduce embeddings with UMAP."""
    print(f"Reducing dimensions with UMAP (cosine metric, min_dist={min_dist})...")
    reducer = UMAP(
        n_neighbors=n_neighbors,
        n_components=n_components,
        min_dist=min_dist,
        metric="cosine",
        random_state=42,
    )
    return reducer.fit_transform(embeddings)


def _cluster_hdbscan(
    embeddings: np.ndarray,
    min_cluster_size: int,
    min_samples: int,
    metric: str = "euclidean",
    cluster_selection_epsilon: float = 0.0,
    cluster_selection_method: str = "leaf",
) -> np.ndarray:
    """Cluster embeddings with HDBSCAN."""
    if metric == "cosine":
        embeddings = normalize(embeddings, norm="l2", copy=True)
        metric = "euclidean"

    print(
        "Clustering with HDBSCAN "
        f"({metric}, {cluster_selection_method}, eps={cluster_selection_epsilon})..."
    )
    clusterer = HDBSCAN(
        min_cluster_size=min_cluster_size,
        min_samples=min_samples,
        metric=metric,
        cluster_selection_method=cluster_selection_method,
        cluster_selection_epsilon=cluster_selection_epsilon,
    )
    return clusterer.fit_predict(embeddings)
