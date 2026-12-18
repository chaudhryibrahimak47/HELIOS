"""Independent checks of the saved HELIOS experiment without refitting predictors."""

from hashlib import file_digest
from itertools import combinations
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, average_precision_score, roc_auc_score, roc_curve

from .common import DATA, MODELS, RESULTS, config, save_json, save_table
from .features import CONVENTIONAL
from .ingestion import MD5, find_archive
from .patterns import DELIMITER, RULE_LABELS, RULE_PATH, SEQ_LABELS, SEQ_PAIR, fit_tail_cuts
from .prediction import (ABLATION, REGISTRY, hss_from_counts, input_frame, load_artifact,
                         score_model, validation_hss_threshold)
from .protocol import SEED, bounded, partition
from .regimes import INPUTS, REGIME_PATH, embedding_x

META = ["window_id", "partition", "harp", "event_id", "magnitude", "start", "last", "issue",
        "prediction_end", "target", "flare_class", "observed_rows", "eligible_quality"]


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def table(name):
    path = RESULTS / name
    return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)


def serial(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digests(paths):
    result = {}
    for path in sorted(paths):
        with path.open("rb") as stream:
            result[path.name] = file_digest(stream, "sha256").hexdigest()
    return result


def check_archives():
    inventory = table("tables/dataset_inventory.csv").set_index("archive")
    records = []
    for name, expected in MD5.items():
        path = find_archive(name)
        with path.open("rb") as stream:
            actual = file_digest(stream, "md5").hexdigest()
        require(actual == expected == inventory.loc[path.name, "md5"], f"Archive checksum mismatch: {path.name}")
        records.append(dict(archive=path.name, bytes=path.stat().st_size, md5=actual))
        print(f"Verified source archive {path.name}", flush=True)
    save_table("tables/verified_archives.csv", pd.DataFrame(records))


def check_dataset():
    cfg = config("dataset")
    observed = pd.Timedelta(hours=cfg["observation_hours"])
    horizon = pd.Timedelta(hours=cfg["prediction_hours"])
    cadence = pd.Timedelta(minutes=cfg["cadence_minutes"])
    frames, retained = {}, {}
    summaries = table("tables/partition_statistics.csv").set_index("partition")
    missing = table("tables/column_quality.csv")
    split = pd.read_parquet(DATA / "metadata" / "split.parquet")
    require(split.window_id.is_unique, "Duplicate split IDs")
    records = []
    for p in range(1, 6):
        frame = pd.read_parquet(DATA / "processed" / f"windows_{p}.parquet", columns=META)
        require(frame.window_id.is_unique and frame.partition.eq(p).all(), f"Unexpected IDs in partition {p}")
        require(frame.target.eq(frame.flare_class.isin(["M", "X"]).astype(int)).all(),
                f"M/X encoding mismatch in partition {p}")
        require((frame.issue - frame.start).eq(observed).all()
                and (frame.issue - frame["last"]).eq(cadence).all()
                and (frame.prediction_end - frame.issue).eq(horizon).all(), f"Timestamp mismatch in partition {p}")
        require(frame.observed_rows.eq(observed // cadence).all(), f"Cadence count mismatch in partition {p}")
        membership = split[split.partition.eq(p)]
        eligible = frame[frame.window_id.isin(membership.window_id)]
        require(len(membership) == len(eligible) and eligible.eligible_quality.all(),
                f"Split contains missing or ineligible rows in partition {p}")
        frames[p], retained[p] = frame, eligible
        trace_file = DATA / "processed" / f"traces_{p}.parquet"
        import pyarrow.parquet as pq
        trace_rows = pq.ParquetFile(trace_file).metadata.num_rows
        counts = dict(windows=len(frame), regions=frame.harp.nunique(), raw_rows=int(frame.observed_rows.sum()),
                      positive=int(frame.target.sum()), eligible=int(frame.eligible_quality.sum()))
        for name, value in counts.items():
            require(value == summaries.loc[p, name], f"Partition {p} {name} disagrees with the saved inventory")
        require(trace_rows == counts["raw_rows"] - summaries.loc[p, "duplicate_within_window"],
                f"Trace count mismatch in partition {p}")
        for label, count in frame.flare_class.value_counts().items():
            require(count == summaries.loc[p, f"class_{label}"], f"Class counts mismatch: {p} {label}")
        raw_missing = int(missing.loc[missing.partition.eq(p), "missing_raw"].sum())
        magnetic_missing = int(missing.loc[missing.partition.eq(p), "missing_after_quality_mask"].sum())
        records.append(dict(partition=p, **counts, retained=len(eligible),
                            retained_positive=int(eligible.target.sum()),
                            first=str(frame.start.min()), last=str(frame["last"].max()),
                            missing_raw_tokens=raw_missing, masked_magnetic_values=magnetic_missing,
                            major_event_ids=frame.loc[frame.target.eq(1), "event_id"].nunique(),
                            **{f"class_{c}": int(frame.flare_class.eq(c).sum()) for c in ["FQ", "B", "C", "M", "X"]}))
    overlaps = []
    for i, j in combinations(frames, 2):
        earlier, later = frames[i], frames[j]
        older_eligible, recent_eligible = retained[i], retained[j]
        harps = set(older_eligible.harp) & set(later.harp)
        events = (set(older_eligible.event_id) & set(recent_eligible.event_id)) - {-1}
        observation_crossings = int((older_eligible.issue > later.start.min()).sum())
        horizon_crossings = int((older_eligible.prediction_end > later.start.min()).sum())
        require(not any([harps, events, observation_crossings, horizon_crossings]), f"Leakage across {i} → {j}")
        overlaps.append(dict(earlier=i, later=j, raw_observation_crossings=int((earlier.issue > later.start.min()).sum()),
                             raw_horizon_crossings=int((earlier.prediction_end > later.start.min()).sum()),
                             observation_crossings=observation_crossings, horizon_crossings=horizon_crossings,
                             shared_harps=len(harps), shared_event_ids=len(events),
                             clearance_hours=(later.start.min() - older_eligible.prediction_end.max()).total_seconds() / 3600))
    all_windows = pd.concat(frames.values(), ignore_index=True)
    known = all_windows[all_windows.event_id.ge(0)]
    positive = all_windows[all_windows.target.eq(1)]
    catalog = pd.read_parquet(DATA / "metadata" / "events.parquet", columns=["flare_id", "peak_time", "goes_class"])
    catalog["peak_time"] = pd.to_datetime(catalog.peak_time)
    linked = known.merge(catalog, left_on="event_id", right_on="flare_id", how="left", validate="many_to_one")
    verified = linked[linked.peak_time.ge(linked.issue) & linked.peak_time.lt(linked.prediction_end)
                      & linked.magnitude.eq(linked.goes_class)]
    result = dict(windows=len(all_windows), measurement_rows=int(all_windows.observed_rows.sum()),
                  harps=all_windows.harp.nunique(), major_windows=len(positive),
                  quality_eligible=int(all_windows.eligible_quality.sum()), model_protocol_windows=len(split),
                  major_rate=float(all_windows.target.mean()), first=str(all_windows.start.min()),
                  last=str(all_windows["last"].max()), observation_hours=cfg["observation_hours"],
                  forecast_hours=cfg["prediction_hours"], cadence_minutes=cfg["cadence_minutes"],
                  unique_event_ids=known.event_id.nunique(), major_event_ids=positive.event_id.nunique(),
                  verified_major_events=verified.loc[verified.target.eq(1), "event_id"].nunique(),
                  verified_major_windows=int(verified.target.sum()), raw_partitions=records)
    save_table("tables/verified_partitions.csv", pd.DataFrame(records))
    save_table("tables/verified_boundaries.csv", pd.DataFrame(overlaps))
    return result


def numbers(mask, labels):
    n = len(labels)
    a, b, hits = mask.sum(), labels.sum(), np.count_nonzero(mask & labels)
    support = hits / n
    confidence = hits / a if a else np.nan
    return [n, a, hits, support, a / n, b / n, confidence, confidence / (b / n) if b else np.nan,
            support - (a / n) * (b / n), (1 - b / n) / (1 - confidence) if confidence != 1 else np.inf]


MINING_MEASURES = ["n_observations", "matches", "joint_count", "support", "antecedent_support",
                   "consequent_support", "confidence", "lift", "leverage", "conviction"]


def check_patterns(discovery, validation, bundle):
    rules = table("rules/association_rules.csv")
    itemsets = table("rules/frequent_itemsets.csv")
    keyed = ["antecedent", "consequent"]
    left = rules[rules.algorithm.eq("Apriori")].set_index(keyed).sort_index()
    right = rules[rules.algorithm.eq("FP-Growth")].set_index(keyed).sort_index()
    require(left.index.is_unique and len(rules) == 2 * len(left), "Duplicate or unexpected rule records")
    pd.testing.assert_frame_equal(left.drop(columns="algorithm"), right.drop(columns="algorithm"))
    apr = itemsets[itemsets.algorithm.eq("Apriori")].set_index("items").sort_index().drop(columns="algorithm")
    fp = itemsets[itemsets.algorithm.eq("FP-Growth")].set_index("items").sort_index().drop(columns="algorithm")
    require(apr.index.is_unique, "Duplicate itemset")
    pd.testing.assert_frame_equal(apr, fp)
    settings = config("model")
    require((apr.support >= settings["rule_min_support"]).all()
            and (apr.length <= settings["rule_max_itemset"]).all()
            and (left.confidence >= settings["rule_min_confidence"]).all(), "Frequent-set limits violated")
    seq = table("rules/sequential_patterns.csv")
    require(not seq.duplicated(["algorithm", "pattern"]).any(), "Duplicate sequential rule")

    r_labels = list(bundle.get("rule_labels", RULE_LABELS))
    s_labels = np.asarray(bundle.get("seq_labels", SEQ_LABELS))
    pair = tuple(bundle.get("seq_pair", SEQ_PAIR))
    left_tag = "Helicity" if pair[0] == "TOTUSJH" else pair[0]
    right_tag = "Shear" if pair[1] == "MEANSHR" else pair[1]

    for frame, prefix in [(discovery, ""), (validation, "validation_")]:
        items = {}
        for feature, cuts in bundle["cuts"].items():
            np.testing.assert_allclose(cuts, fit_tail_cuts(discovery[feature], (0.50, 0.80, 0.95)))
            series = frame[feature].to_numpy()
            for level, label in enumerate(r_labels):
                items[f"{feature}={label}"] = np.isfinite(series) & (np.searchsorted(cuts, series, side="right") == level)
        labels = {f"Class={k}": frame.flare_class.eq(k).to_numpy() for k in frame.flare_class.unique()}
        labels["Outcome=Major"] = frame.target.eq(1).to_numpy()
        labels["Outcome=Non-major"] = ~labels["Outcome=Major"]
        pd_metrics = [prefix + name for name in MINING_MEASURES]
        for (antecedent, consequent), row in left.iterrows():
            tokens = antecedent.split(DELIMITER)
            require(set(tokens) <= items.keys(), "Rule antecedent contains nonmagnetic information")
            matches = np.logical_and.reduce([items[token] for token in tokens])
            actual = labels.get(consequent, np.zeros(len(frame), dtype=bool))
            np.testing.assert_allclose(row[pd_metrics].to_numpy(dtype=float), numbers(matches, actual), atol=1e-12)
        magnetic = {}
        for name, cuts in bundle["sequence_cuts"].items():
            cols = [f"{name}__segment{i}" for i in range(4)]
            np.testing.assert_allclose(cuts, fit_tail_cuts(discovery[cols].to_numpy().ravel(), (0.75, 0.93)))
            x = frame[cols].to_numpy()
            magnetic[name] = np.where(np.isfinite(x), s_labels[
                np.searchsorted(cuts, x, side="right")], "Missing")
        states = np.char.add(np.char.add(f"{left_tag}:", magnetic[pair[0]]),
                             np.char.add(f"/{right_tag}:", magnetic[pair[1]]))
        for _, row in seq.iterrows():
            tokens = row.pattern.split(" → ")
            indices = (
                (range(start, start + len(tokens)) for start in range(5 - len(tokens)))
                if row.algorithm == "N-gram" else combinations(range(4), len(tokens))
            )
            matches = np.logical_or.reduce([(states[:, list(idx)] == tokens).all(axis=1) for idx in indices])
            np.testing.assert_allclose(row[pd_metrics].to_numpy(dtype=float),
                                       numbers(matches, labels["Outcome=Major"]), atol=1e-12)
    primary = left.reset_index().query("consequent == 'Outcome=Major'")
    strongest = primary.sort_values(["validation_lift", "validation_matches"], ascending=False).iloc[0]
    return dict(rules=len(left), frequent_itemsets=len(apr), sequential=len(seq), major_rules=len(primary),
                strongest=strongest[["antecedent", "confidence", "lift", "validation_lift",
                                     "validation_confidence", "validation_matches"]].to_dict())


def check_regimes(discovery, validation, bundle, size):
    sample = bounded(discovery, size)
    inputs = bundle.get("inputs", INPUTS)
    for key, q in [("lower", .005), ("upper", .995)]:
        np.testing.assert_allclose(bundle[key], sample[inputs].quantile(q))
    x = embedding_x(sample, bundle)
    kmeans = bundle["kmeans"]
    elbow = table("clusters/kmeans_elbow.csv")
    winner = elbow.loc[elbow.selected].iloc[0] if "selected" in elbow.columns else elbow.loc[elbow.silhouette.idxmax()]
    require(kmeans.n_clusters == winner.k, "Saved K-Means k disagrees with selected elbow row")
    np.testing.assert_allclose(kmeans.inertia_, winner.inertia)
    profiles = table("clusters/profiles.csv").query("algorithm == 'K-Means'").set_index("cluster")
    actual = sample.assign(cluster=kmeans.predict(x)).groupby("cluster").target.agg(["size", "mean"])
    np.testing.assert_array_equal(actual["size"], profiles.population)
    np.testing.assert_allclose(actual["mean"], profiles.flare_prevalence)
    saved = table("clusters/comparison.csv").set_index("algorithm")
    grids = [("DBSCAN", table("clusters/dbscan_search.csv"), .50, 2),
             ("HDBSCAN", table("clusters/hdbscan_search.csv"), .25, 2)]
    for method, grid, floor, min_c in grids:
        qualifying = grid[grid.assigned_fraction.ge(floor) & grid.clusters.ge(min_c) & grid.silhouette.notna()].copy()
        if not qualifying.empty:
            selected = qualifying.loc[(qualifying.assigned_fraction * qualifying.silhouette).idxmax()]
            np.testing.assert_allclose(saved.loc[method, ["clusters", "assigned_fraction", "silhouette"]].astype(float),
                                       selected[["clusters", "assigned_fraction", "silhouette"]].astype(float))
    require(bundle["lof"].novelty, "LOF must support unseen observations")
    point_types = table("clusters/dbscan_point_types.csv").set_index("point_type")["count"]
    np.testing.assert_allclose(point_types.loc["noise"] / len(sample), saved.loc["DBSCAN", "noise_fraction"])
    require(point_types.sum() == len(sample), "DBSCAN core, border and noise counts do not reconcile")
    anomalies = table("clusters/validation_anomalies.parquet").set_index("window_id")
    summary = table("clusters/anomaly_summary.csv")
    probes = validation.sample(min(1200, len(validation)), random_state=SEED)
    valid_x = embedding_x(probes, bundle)
    for name, model in [("isolation_score", bundle["isolation"]), ("lof_score", bundle["lof"])]:
        np.testing.assert_allclose(-model.score_samples(valid_x), anomalies.loc[probes.window_id, name], atol=1e-11)
        cutoff = bundle["thresholds"][name]
        np.testing.assert_allclose(cutoff, np.quantile(-model.score_samples(x), 0.95), atol=1e-11)
        high = anomalies[name] >= cutoff
        for group, mask in [("Above discovery 95th percentile", high),
                            ("Within discovery 95th percentile", ~high)]:
            row = summary[(summary.score == name) & (summary.group == group)].iloc[0]
            require(int(mask.sum()) == row.windows, "Anomaly summary window count mismatch")
            if mask.any():
                np.testing.assert_allclose(anomalies.loc[mask, "target"].mean(), row.major_rate)
    # An auxiliary cluster stability probe. Saved clustering artifacts remain untouched.
    rng = np.random.default_rng(SEED)
    harps = sample.harp.unique()
    reference = kmeans.predict(x)
    stability = []
    for i in range(6):
        chosen = rng.choice(harps, size=int(len(harps) * .8), replace=False)
        alt = KMeans(n_clusters=kmeans.n_clusters, n_init=8, random_state=SEED + i)
        alt.fit(x[sample.harp.isin(chosen).to_numpy()])
        stability.append(adjusted_rand_score(reference, alt.predict(x)))
    save_table("clusters/kmeans_stability_audit.csv", pd.DataFrame(
        {"replicate": np.arange(1, len(stability) + 1), "harp_fraction": .8, "adjusted_rand": stability}))
    return dict(k=int(kmeans.n_clusters), embed_dims=int(bundle.get("embed_dims", x.shape[1])),
                best_silhouette=float(winner.silhouette),
                stability_median=float(np.median(stability)), stability_min=float(np.min(stability)),
                top_cluster=int(actual["mean"].idxmax()), top_cluster_rate=float(actual["mean"].max()),
                top_cluster_support=int(actual.loc[actual["mean"].idxmax(), "size"]))


def scores_from_counts(y, scores, threshold):
    positive = np.asarray(y, dtype=bool)
    forecast = scores >= threshold
    tp, fp = np.count_nonzero(positive & forecast), np.count_nonzero(~positive & forecast)
    fn, tn = np.count_nonzero(positive & ~forecast), np.count_nonzero(~positive & ~forecast)
    tpr, tnr = tp / (tp + fn), tn / (tn + fp)
    div = lambda a, b: a / b if b else 0.
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, recall=tpr, precision=div(tp, tp + fp),
                balanced_accuracy=(tpr + tnr) / 2, accuracy=(tp + tn) / len(y),
                f1=div(2 * tp, 2 * tp + fp + fn), tss=tpr + tnr - 1,
                hss=hss_from_counts(tp, fp, fn, tn),
                roc_auc=roc_auc_score(y, scores), average_precision=average_precision_score(y, scores),
                mcc=div(tp * tn - fp * fn, (float(tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)) ** .5))


def check_models(train, validation, test, pattern_bundle, regime_bundle, env):
    registry = serial(REGISTRY)
    chosen = serial(DATA / "metadata" / "selected.json")["features"]
    require(len(chosen) == len(set(chosen)) and set(chosen) <= set(CONVENTIONAL), "Metadata entered magnetic inputs")
    matrices = [input_frame(frame, chosen, pattern_bundle, regime_bundle) for frame in (train, validation, test)]
    x, val_x, test_x = matrices
    signatures = table("rules/model_patterns.csv").feature.tolist()
    variant_features = [chosen, chosen + signatures, list(x)]
    metadata = ["window_id", "harp", "target", "magnitude", "event_id", "forecast_class", "prediction_end"]
    require(not (set(x) & set(metadata)), "Label-derived metadata entered model matrix")
    original_scores = table("predictions/test_scores.parquet")
    require(not original_scores.duplicated(["model", "window_id"]).any(), "Duplicate test predictions")
    context = table("predictions/test_context.parquet").set_index("window_id").reindex(test.window_id)
    np.testing.assert_array_equal(context.target, test.target)
    for name in x:
        np.testing.assert_allclose(context[name], test_x[name], atol=1e-10)
    saved = table("metrics/classification.csv").set_index(["split", "model"])
    y = train.target.to_numpy()
    small = train.window_id.isin(bounded(train, env["budget"]["expensive_sample"]).window_id).to_numpy()
    undersampled = np.random.default_rng(SEED).choice(np.flatnonzero(y == 0), int(y.sum()) * 4, replace=False)
    under_idx = np.sort(np.r_[undersampled, np.flatnonzero(y == 1)])
    ablation_parameters, records = [], []
    for label, entry in registry["models"].items():
        artifact = load_artifact(entry)
        fields = artifact["columns"]
        require(fields == variant_features[artifact["variant"]], f"Unexpected predictor columns in {label}")
        pipeline = artifact["pipeline"]
        require(pipeline[-1].classes_.tolist() == [0, 1], f"Unexpected positive class in {label}")
        indices = (np.flatnonzero(small) if label in {"KNN", "SVM"} else under_idx
                   if label == "Logistic · Undersampled" else np.arange(len(train)))
        fit = x[fields].iloc[indices]
        require(len(fit) == entry["fit_windows"] and y[indices].sum() == entry["fit_positives"],
                f"Training-only sample count mismatch in {label}")
        require(pipeline[1].n_samples_seen_ == len(fit), f"Scaler training sample mismatch in {label}")
        np.testing.assert_allclose(pipeline[0].statistics_, fit.median().fillna(0), rtol=1e-12)
        imputed = pipeline[0].transform(fit)
        compressed = pipeline[1]._compress(imputed) if hasattr(pipeline[1], "_compress") else imputed
        np.testing.assert_allclose(pipeline[1].mean_, np.nanmean(compressed, axis=0), rtol=1e-12)
        expected_var = np.nanvar(compressed, axis=0)
        expected_var = np.where(expected_var > 0, expected_var, 1.0)
        np.testing.assert_allclose(pipeline[1].var_, expected_var, rtol=1e-10)
        val_s = score_model(pipeline, val_x[fields])
        test_s = score_model(pipeline, test_x[fields])
        threshold = float(entry["threshold"])
        require(threshold == artifact["threshold"], f"Threshold registry mismatch in {label}")
        if label == "Majority class":
            require(threshold == .5 and np.count_nonzero(test_s >= threshold) == 0, "Majority baseline is not all negative")
        else:
            fpr, tpr, cuts = roc_curve(validation.target, val_s, drop_intermediate=False)
            position = np.flatnonzero(np.isclose(tpr - fpr, (tpr - fpr).max(), atol=1e-12, rtol=0))[-1]
            np.testing.assert_allclose(threshold, cuts[position], atol=1e-12)
            hss_thr, _ = validation_hss_threshold(validation.target, val_s)
            np.testing.assert_allclose(float(entry["hss_threshold"]), hss_thr, atol=1e-12)
        for split, data, scores in [("Validation", validation, val_s), ("Test", test, test_s)]:
            metrics = scores_from_counts(data.target.to_numpy(), scores, threshold)
            old = saved.loc[(split, label)]
            require(old.n_windows == len(data), f"Inconsistent {split} population in {label}")
            np.testing.assert_allclose([old[n] for n in metrics], list(metrics.values()), atol=1e-10)
            require(np.isfinite(old.brier_calibrated) and np.isfinite(old.bss_calibrated),
                    f"Missing calibration metrics in {label}")
            records.append(dict(model=label, split=split, threshold=threshold, n_windows=len(data),
                                n_features=len(fields), **metrics,
                                hss_at_hss=float(old.hss_at_hss), precision_at_hss=float(old.precision_at_hss),
                                recall_at_hss=float(old.recall_at_hss), f1_at_hss=float(old.f1_at_hss),
                                brier_calibrated=float(old.brier_calibrated),
                                bss_calibrated=float(old.bss_calibrated)))
        expected = original_scores[original_scores.model.eq(label)].set_index("window_id").reindex(test.window_id)
        require(len(expected) == len(test) and expected.score.notna().all()
                and int(original_scores.model.eq(label).sum()) == len(test), f"Nonidentical test rows in {label}")
        np.testing.assert_allclose(expected.score, test_s, atol=1e-9)
        np.testing.assert_array_equal(expected.predicted, test_s >= threshold)
        if label in ABLATION:
            ablation_parameters.append(json.dumps(pipeline[-1].get_params(), sort_keys=True))
        print(f"Verified predictions, metrics and fit boundaries for {label}", flush=True)
    require(all(ablation_parameters[0] == other for other in ablation_parameters), "Ablation hyperparameters differ")
    measurements = pd.DataFrame(records)
    best = measurements[measurements.split.eq("Validation")].sort_values("average_precision", ascending=False).iloc[0]
    require(best.model == registry["best_validation"], "Reported winner disagrees with validation AP")
    save_table("metrics/verified_classification.csv", measurements)
    return dict(best=best.model, best_validation_ap=float(best.average_precision),
                best_test_ap=float(measurements.query("split == 'Test' and model == @best.model").average_precision.iloc[0]),
                models=len(registry["models"]), holdout_windows=len(test),
                ablation=measurements[measurements.model.isin(ABLATION)].to_dict("records"))


def run_verification(archive_hashes=False):
    paths = [*MODELS.glob("*.joblib"), REGISTRY]
    before = digests(paths)
    if archive_hashes:
        check_archives()
    dataset = check_dataset()
    env = serial(DATA / "metadata" / "environment.json")
    p1, p4, p5 = (partition(n) for n in (1, 4, 5))
    train = pd.concat([partition(2), partition(3)], ignore_index=True)
    patterns, regimes = joblib.load(RULE_PATH), joblib.load(REGIME_PATH)
    mining = check_patterns(p1, p4, patterns)
    cluster = check_regimes(p1, p4, regimes, env["budget"]["cluster_sample"])
    models = check_models(train, p4, p5, patterns, regimes, env)
    require(digests(paths) == before, "Verification modified a frozen model")
    save_json(DATA / "metadata" / "final_verification.json", {
        "dataset": dataset, "mining": mining, "clustering": cluster, "models": models,
        "archive_hashes_verified": archive_hashes, "frozen_model_sha256": before,
    })
    print("Verification passed with all saved model bytes preserved", flush=True)
