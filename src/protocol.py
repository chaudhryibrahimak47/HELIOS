"""Chronological splits and shared validation utilities."""

from itertools import combinations
import json

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from .common import DATA, config, save_json, save_table

SPLIT_PATH = DATA / "metadata" / "split.parquet"
SEED = config("model")["seed"]


def audit_pair(a, b):
    shared = set(a.harp) & set(b.harp)
    overlap = int((a.issue > b.start.min()).sum()) if len(b) else 0
    horizon = int((a.prediction_end > b.start.min()).sum()) if len(b) else 0
    first_forecast = b.issue.min()
    return dict(shared_harps=len(shared), prior_observation_windows_crossing_later_start=overlap,
                prior_observation_dates_at_or_after_later_start=int((a.start >= b.start.min()).sum()),
                prior_forecast_windows_crossing_later_start=horizon,
                prior_forecast_windows_crossing_later_forecast=int((a.prediction_end > first_forecast).sum()))


def purge_pair(a, b):
    """Remove earlier windows whose complete information interval or HARP bridges the boundary."""
    return a.loc[(a.prediction_end <= b.start.min()) & ~a.harp.isin(b.harp)]


def assert_clean(a, b):
    if a.empty or b.empty:
        raise ValueError("Temporal split has no rows")
    if a.prediction_end.max() > b.start.min() or set(a.harp) & set(b.harp):
        raise ValueError("Cross-partition information or HARP leakage")
    if a.target.nunique() != 2 or b.target.nunique() != 2:
        raise ValueError("A chronological split lacks both outcome classes")


def read_raw_partition(n, columns=None):
    return pd.read_parquet(DATA / "processed" / f"windows_{n}.parquet", columns=columns)


def prepare_splits():
    settings = config("dataset")
    partitions = [*settings["training"], settings["validation"], settings["testing"]]
    if partitions != [1, 2, 3, 4, 5]:
        raise ValueError("This benchmark protocol expects chronological partitions 1 through 5")
    cols = ["window_id", "partition", "harp", "start", "issue", "last", "prediction_end",
            "target", "flare_class", "eligible_quality"]
    raw = {n: read_raw_partition(n, cols) for n in partitions}
    eligible = {n: df[df.eligible_quality].copy() for n, df in raw.items()}
    pairs = []
    for a, b in combinations(partitions, 2):
        pairs.append(dict(earlier=a, later=b, stage="original", **audit_pair(raw[a], raw[b])))
    # The minimum boundary uses original later windows, so quality filtering cannot
    # soften it. Grouping also uses all later benchmark HARP identifiers.
    retained = {5: eligible[5]}
    for n in reversed(partitions[:-1]):
        later = pd.concat([raw[i] for i in partitions if i > n], ignore_index=True)
        retained[n] = purge_pair(eligible[n], later)
    for a, b in combinations(partitions, 2):
        assert_clean(retained[a], retained[b])
        pairs.append(dict(earlier=a, later=b, stage="retained", **audit_pair(retained[a], retained[b])))
    roles = {1: "discovery", 2: "fit_inner", 3: "validation_inner", 4: "validation", 5: "test"}
    protocol = []
    for n in partitions:
        for label, original in raw[n].groupby("flare_class"):
            valid = int((eligible[n].flare_class == label).sum())
            kept = int((retained[n].flare_class == label).sum())
            protocol.append(dict(partition=n, role=roles[n], flare_class=label,
                                 original=len(original), after_quality=valid, retained=kept,
                                 quality_exclusions=len(original) - valid, temporal_exclusions=valid - kept))
    split = pd.concat([retained[n][["window_id", "partition"]].assign(role=roles[n])
                       for n in partitions], ignore_index=True)
    path = SPLIT_PATH.with_suffix(".parquet.tmp")
    split.to_parquet(path, index=False)
    path.replace(SPLIT_PATH)
    save_table("tables/temporal_overlap.csv", pd.DataFrame(pairs))
    save_table("tables/split_population.csv", pd.DataFrame(protocol))
    save_json(DATA / "metadata" / "protocol.json", {
        "roles": roles, "counts": {n: len(retained[n]) for n in partitions},
        "boundary": "Earlier prediction_end <= earliest original later observation start; no shared HARP",
    })
    print("Retained evaluation windows:", {n: len(retained[n]) for n in partitions}, flush=True)


def partition(n, eligible=True):
    frame = read_raw_partition(n)
    if eligible:
        membership = pd.read_parquet(SPLIT_PATH, filters=[("partition", "==", n)])
        frame = frame[frame.window_id.isin(membership.window_id)]
    return frame.sort_values(["issue", "window_id"]).reset_index(drop=True)


def bounded(frame, count, seed=SEED):
    """HARP-grouped stratified subsampling preserving active-region coherence."""
    if count >= len(frame):
        return frame
    if "harp" not in frame.columns or frame.harp.nunique() < 4:
        chosen, _ = train_test_split(np.arange(len(frame)), train_size=count,
                                     stratify=frame.target, random_state=seed)
        return frame.iloc[np.sort(chosen)].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    harp_stats = frame.groupby("harp", sort=True).agg(
        size=("target", "size"),
        flaring=("target", "max"),
    )
    fraction = count / len(frame)
    chosen_harps = []
    for flare_flag in (1, 0):
        group = harp_stats[harp_stats.flaring == flare_flag]
        if group.empty:
            continue
        order = rng.permutation(group.index.to_numpy())
        target_rows = max(1, int(round(group["size"].sum() * fraction)))
        running = 0
        for h in order:
            chosen_harps.append(h)
            running += int(group.loc[h, "size"])
            if running >= target_rows:
                break
    selected = frame[frame.harp.isin(set(chosen_harps))]
    if selected.target.nunique() < 2:
        chosen, _ = train_test_split(np.arange(len(frame)), train_size=count,
                                     stratify=frame.target, random_state=seed)
        return frame.iloc[np.sort(chosen)].reset_index(drop=True)
    return selected.reset_index(drop=True)
