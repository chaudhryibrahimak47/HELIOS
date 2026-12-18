"""Unsupervised magnetic regimes and novelty scores fitted in discovery time."""

from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage
from sklearn.cluster import AgglomerativeClustering, DBSCAN, HDBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors
from sklearn.pipeline import make_pipeline

from .common import MODELS, atomic, save_table
from .features import DISPLAY_PARAMETERS, PARAMETERS
from .protocol import SEED, bounded, partition
from .transforms import SkewAwareScaler

REGIME_PATH = MODELS / "regimes.joblib"
INPUTS = [f"{p}__{s}" for p in PARAMETERS for s in ("mean", "std", "slope")]
PROFILE_INPUTS = [f"{p}__{s}" for p in DISPLAY_PARAMETERS for s in ("mean", "std", "slope")]


def embedding_x(frame, bundle):
    inputs = bundle.get("inputs", INPUTS)
    values = frame[inputs].clip(bundle["lower"], bundle["upper"], axis=1)
    return bundle["preprocess"].transform(values)


def regime_features(frame, bundle):
    x = embedding_x(frame, bundle)
    kmeans = bundle["kmeans"]
    distances = kmeans.transform(x)
    labels = distances.argmin(axis=1)
    nearest = distances[np.arange(len(x)), labels]
    runner_up = np.partition(distances, 1, axis=1)[:, 1]
    return pd.DataFrame({
        **{f"regime_{i}": (labels == i).astype("int8") for i in range(kmeans.n_clusters)},
        "regime_distance_margin": (runner_up - nearest) / np.maximum(runner_up, 1e-12),
        "isolation_score": -bundle["isolation"].score_samples(x),
        "lof_score": -bundle["lof"].score_samples(x),
    }, index=frame.index)


def cluster_metrics(x, labels):
    keep = labels >= 0
    unique, counts = np.unique(labels[keep], return_counts=True)
    if len(unique) > 1 and keep.sum() > len(unique):
        metrics = {
            "silhouette": float(silhouette_score(x[keep], labels[keep], sample_size=min(2200, int(keep.sum())),
                                                 random_state=SEED)),
            "davies_bouldin": float(davies_bouldin_score(x[keep], labels[keep])),
            "calinski_harabasz": float(calinski_harabasz_score(x[keep], labels[keep])),
        }
    else:
        metrics = {"silhouette": np.nan, "davies_bouldin": np.nan, "calinski_harabasz": np.nan}
    min_frac = float(counts.min() / len(labels)) if len(counts) else 0.0
    return dict(clusters=len(unique), assigned_fraction=float(keep.mean()),
                noise_fraction=float((~keep).mean()), min_cluster_fraction=min_frac, **metrics)


def select_kmeans(elbow_rows, model_fits):
    """Prefer multi-regime k >= 3 with balanced support (>= 4%) and highest silhouette."""
    qualifying = [(row, fit) for row, fit in zip(elbow_rows, model_fits)
                  if row["k"] >= 3 and row["min_cluster_fraction"] >= 0.04 and np.isfinite(row["silhouette"])]
    if qualifying:
        winner_row, winner_fit = max(qualifying, key=lambda pair: pair[0]["silhouette"])
    else:
        winner_row, winner_fit = max(zip(elbow_rows, model_fits), key=lambda pair: pair[0]["silhouette"])
    return winner_row["k"], winner_fit


def run_regimes(budget):
    train = partition(1)
    sample = bounded(train, budget["cluster_sample"])
    inputs = [c for c in INPUTS if c in sample.columns]
    profile_cols = [c for c in PROFILE_INPUTS if c in sample.columns]
    lower, upper = (sample[inputs].quantile(q) for q in (0.005, 0.995))

    # Skew-aware transform + orthogonal PCA embedding retaining 90% variance for metric stability.
    preprocess = make_pipeline(
        SimpleImputer(strategy="median"),
        SkewAwareScaler(clip_std=6.0),
        PCA(n_components=0.90, svd_solver="full", random_state=SEED),
    )
    x = preprocess.fit_transform(sample[inputs].clip(lower, upper, axis=1))
    embed_dims = x.shape[1]

    model_fits, elbow = [], []
    for k in range(2, 9):
        start = perf_counter()
        model = KMeans(n_clusters=k, n_init=15, random_state=SEED).fit(x)
        elapsed = perf_counter() - start
        metrics = cluster_metrics(x, model.labels_)
        row = dict(k=k, inertia=float(model.inertia_), silhouette=metrics["silhouette"],
                   davies_bouldin=metrics["davies_bouldin"], calinski_harabasz=metrics["calinski_harabasz"],
                   min_cluster_fraction=metrics["min_cluster_fraction"], seconds=elapsed)
        elbow.append(row)
        model_fits.append((model, elapsed))
    chosen_k, (kmeans, km_time) = select_kmeans(elbow, model_fits)
    for row in elbow:
        row["selected"] = row["k"] == chosen_k
    save_table("clusters/kmeans_elbow.csv", pd.DataFrame(elbow))
    fits = [("K-Means", kmeans.labels_, np.full(len(x), "assigned"), np.full(len(x), np.nan), km_time)]

    start = perf_counter()
    hier = AgglomerativeClustering(n_clusters=kmeans.n_clusters, linkage="ward").fit(x)
    fits.append(("Hierarchical", hier.labels_, np.full(len(x), "assigned"), np.full(len(x), np.nan),
                 perf_counter() - start))
    dendrogram = linkage(x[np.random.default_rng(SEED).choice(len(x), min(220, len(x)), replace=False)],
                         method="ward")
    save_table("clusters/dendrogram.csv", pd.DataFrame(dendrogram, columns=["left", "right", "distance", "count"]))

    grid, tests = [], []
    for min_pts in (10, 20):
        distances = NearestNeighbors(n_neighbors=min_pts, n_jobs=budget["threads"]).fit(x).kneighbors(x)[0][:, -1]
        for q in (0.40, 0.55, 0.70, 0.82, 0.90):
            eps = float(np.quantile(distances, q))
            start = perf_counter()
            db = DBSCAN(eps=eps, min_samples=min_pts, n_jobs=budget["threads"]).fit(x)
            seconds = perf_counter() - start
            metrics = cluster_metrics(x, db.labels_)
            grid.append(dict(min_samples=min_pts, k_distance_quantile=q, eps=eps, seconds=seconds, **metrics))
            objective = metrics["silhouette"] * metrics["assigned_fraction"]
            if metrics["assigned_fraction"] >= 0.50 and np.isfinite(objective):
                tests.append((objective, db, seconds))
    save_table("clusters/dbscan_search.csv", pd.DataFrame(grid))
    if tests:
        _, db, db_elapsed = max(tests, key=lambda row: row[0])
    else:
        db, db_elapsed = db, seconds
    db_types = np.where(db.labels_ < 0, "noise", "border")
    db_types[db.core_sample_indices_] = "core"
    fits.append(("DBSCAN", db.labels_, db_types, np.full(len(x), np.nan), db_elapsed))

    hdb_outputs, hdb_search = [], []
    for min_size, neighbors, method in [
        (35, 8, "eom"), (50, 10, "eom"), (80, 12, "eom"),
        (30, 6, "leaf"), (50, 8, "leaf"), (80, 10, "leaf"),
    ]:
        start = perf_counter()
        candidate = HDBSCAN(min_cluster_size=min_size, min_samples=neighbors,
                            cluster_selection_method=method, n_jobs=budget["threads"], copy=True).fit(x)
        duration = perf_counter() - start
        measures = cluster_metrics(x, candidate.labels_)
        coverage = measures["assigned_fraction"]
        objective = measures["silhouette"] * coverage
        eligible = coverage >= 0.25 and measures["clusters"] >= 2 and np.isfinite(objective)
        hdb_search.append(dict(min_cluster_size=min_size, min_samples=neighbors, method=method,
                               seconds=duration, **measures))
        hdb_outputs.append(((eligible, objective if eligible else coverage), candidate, duration))
    _, hdbscan, hdb_elapsed = max(hdb_outputs, key=lambda result: result[0])
    save_table("clusters/hdbscan_search.csv", pd.DataFrame(hdb_search))
    fits.append(("HDBSCAN", hdbscan.labels_, np.where(hdbscan.labels_ < 0, "noise", "assigned"),
                 hdbscan.probabilities_, hdb_elapsed))

    # First two orthogonal coordinates of the fitted PCA embedding supply the 2D display.
    xy = x[:, :2]
    comparison, profiles, views = [], [], []
    for algorithm, labels, membership, strength, seconds in fits:
        comparison.append(dict(algorithm=algorithm, sample_windows=len(x), embed_dims=embed_dims,
                               seconds=seconds, **cluster_metrics(x, labels)))
        points = sample[["window_id", "harp", "issue", "target", *profile_cols]].assign(
            cluster=labels, algorithm=algorithm, point_type=membership, strength=strength,
            PC1=xy[:, 0], PC2=xy[:, 1])
        group = points.groupby("cluster")
        profiles.append(group[profile_cols].median().assign(
            population=group.size(), flare_prevalence=group.target.mean(),
            membership_strength=group.strength.mean(), algorithm=algorithm).reset_index())
        views.append(points.sample(min(len(points), budget["visualization_sample"]), random_state=SEED))
    save_table("clusters/comparison.csv", pd.DataFrame(comparison))
    save_table("clusters/profiles.csv", pd.concat(profiles))
    save_table("clusters/projections.parquet", pd.concat(views))
    save_table("clusters/dbscan_point_types.csv",
               pd.Series(db_types).value_counts().rename_axis("point_type").reset_index(name="count"))

    isolation = IsolationForest(n_estimators=150, max_samples=512, contamination=0.05,
                                random_state=SEED, n_jobs=budget["threads"]).fit(x)
    lof = LocalOutlierFactor(n_neighbors=25, novelty=True, contamination=0.05,
                             n_jobs=budget["threads"]).fit(x)
    # Freeze 95th-percentile anomaly thresholds strictly on Partition 1 (discovery), zero P4 leakage.
    discovery_thresholds = {
        "isolation_score": float(np.quantile(-isolation.score_samples(x), 0.95)),
        "lof_score": float(np.quantile(-lof.score_samples(x), 0.95)),
    }
    bundle = dict(
        inputs=inputs, preprocess=preprocess, lower=lower, upper=upper,
        kmeans=kmeans, isolation=isolation, lof=lof,
        thresholds=discovery_thresholds, embed_dims=embed_dims,
    )
    atomic(REGIME_PATH, lambda p: joblib.dump(bundle, p))

    valid = partition(4)
    novelty = regime_features(valid, bundle)
    novelty = valid[["window_id", "harp", "issue", "target", "flare_class"]].join(novelty)
    save_table("clusters/validation_anomalies.parquet", novelty)
    summaries = []
    for name in ("isolation_score", "lof_score"):
        cutoff = discovery_thresholds[name]
        high = novelty[name] >= cutoff
        for mask, group in [(high, "Above discovery 95th percentile"), (~high, "Within discovery 95th percentile")]:
            summaries.append(dict(
                score=name, group=group, discovery_threshold=cutoff,
                windows=int(mask.sum()),
                validation_fraction=float(mask.mean()),
                major_rate=float(novelty.loc[mask, "target"].mean()) if mask.any() else np.nan,
            ))
    save_table("clusters/anomaly_summary.csv", pd.DataFrame(summaries))
    print(f"Regimes: {kmeans.n_clusters} K-Means clusters in {embed_dims}D skew-aware PCA space, "
          f"four algorithms evaluated", flush=True)
