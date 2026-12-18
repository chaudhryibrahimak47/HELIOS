"""Training-only statistical, wrapper, embedded and optimization experiments."""

from collections import Counter
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.stats import MonteCarloMethod, chi2_contingency, false_discovery_control
from sklearn.decomposition import PCA
from sklearn.ensemble import (ExtraTreesClassifier, HistGradientBoostingClassifier,
                              RandomForestClassifier)
from sklearn.feature_selection import mutual_info_classif
from sklearn.impute import KNNImputer, SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler

from .common import DATA, save_json, save_table
from .features import CONVENTIONAL
from .protocol import SEED, bounded, partition
from .transforms import SkewAwareScaler

DYNAMIC_SUFFIXES = ("__slope", "__change", "__volatility", "__std", "__iqr", "__range", "__max_step")


def classifier(penalty="l2"):
    return LogisticRegression(solver="liblinear", l1_ratio=int(penalty == "l1"),
                              C=0.25, class_weight="balanced", max_iter=500, random_state=SEED)


def tree_probe():
    return HistGradientBoostingClassifier(
        max_depth=4, max_iter=90, learning_rate=0.075, l2_regularization=2.0,
        min_samples_leaf=40, random_state=SEED,
    )


def chi_square(frame, names):
    # One window per HARP reduces direct dependence from repeated sliding windows.
    representatives = frame.sample(frac=1, random_state=SEED).drop_duplicates("harp")
    results = []
    for name in names:
        bins = frame[name].quantile([1 / 3, 2 / 3]).dropna().unique()
        values = representatives[name]
        valid = values.notna()
        table = pd.crosstab(np.digitize(values[valid], bins), representatives.loc[valid, "target"])
        if min(table.shape) < 2:
            results.append((name, np.nan, np.nan, np.nan, False, int(valid.sum()), "Unavailable"))
            continue
        statistic, p, _, expected = chi2_contingency(table, correction=False)
        minimum = expected.min()
        method = "Asymptotic"
        if minimum < 5:
            resampling = MonteCarloMethod(n_resamples=4999, rng=np.random.default_rng(SEED))
            p = chi2_contingency(table, correction=False, method=resampling).pvalue
            method = "Fixed-margin Monte Carlo"
        results.append((name, statistic, p, minimum, bool(minimum >= 5), int(valid.sum()), method))
    out = pd.DataFrame(results, columns=["feature", "chi_square", "p_value", "min_expected",
                                         "assumptions_met", "regions", "p_method"])
    valid = out.p_value.notna()
    out.loc[valid, "bh_adjusted_p"] = false_discovery_control(out.loc[valid, "p_value"].to_numpy())
    return out.sort_values(["p_value", "chi_square"], ascending=[True, False])


def correlation_filter(correlation, order, size, max_corr=0.85, max_per_param=2):
    chosen, param_counts = [], Counter()
    for name in order:
        param = name.split("__")[0]
        if param_counts[param] >= max_per_param:
            continue
        if all(abs(correlation.loc[name, prev]) < max_corr for prev in chosen):
            chosen.append(name)
            param_counts[param] += 1
        if len(chosen) == size:
            break
    # If strict cap yields fewer than requested, relax per-parameter cap before relaxing correlation.
    if len(chosen) < size:
        for name in order:
            if name in chosen:
                continue
            if all(abs(correlation.loc[name, prev]) < max_corr for prev in chosen):
                chosen.append(name)
            if len(chosen) == size:
                break
    return chosen


def subset_diagnostics(columns, spearman):
    params = {c.split("__")[0] for c in columns}
    dynamic = sum(c.endswith(DYNAMIC_SUFFIXES) for c in columns)
    if len(columns) > 1:
        sub = spearman.loc[columns, columns].abs().to_numpy().copy()
        np.fill_diagonal(sub, 0.0)
        max_corr = float(np.nanmax(sub))
    else:
        max_corr = 0.0
    return len(params), dynamic, max_corr


def greedy_select(candidates, score, size, forward):
    chosen = [] if forward else list(candidates)
    while len(chosen) != size:
        trials = ([*chosen, n] for n in candidates if n not in chosen) if forward else (
            [n for n in chosen if n != remove] for remove in chosen)
        chosen = max(trials, key=score)
    return chosen


def optimize(candidates, score, size, method):
    """Binary-cardinality Genetic Algorithm and Particle Swarm subset optimization."""
    rng = np.random.default_rng(SEED)
    population, iterations = 24, 25
    dimension = len(candidates)

    def repair(mask):
        idx = np.flatnonzero(mask)
        if len(idx) > size:
            drop = rng.choice(idx, size=len(idx) - size, replace=False)
            mask[drop] = False
        elif len(idx) < size:
            off = np.flatnonzero(~mask)
            add = rng.choice(off, size=size - len(idx), replace=False)
            mask[add] = True
        return mask

    def to_subset(mask):
        return [candidates[i] for i in np.flatnonzero(mask)]

    if method == "GA":
        pop = []
        for _ in range(population):
            m = np.zeros(dimension, dtype=bool)
            m[rng.choice(dimension, size=size, replace=False)] = True
            pop.append(m)
        best_mask, best_val = None, -np.inf
        for _ in range(iterations):
            vals = np.array([score(to_subset(m)) for m in pop])
            order = np.argsort(vals)[::-1]
            if vals[order[0]] > best_val:
                best_val = float(vals[order[0]])
                best_mask = pop[order[0]].copy()
            elites = [pop[i].copy() for i in order[:4]]
            children = []
            while len(children) < population - len(elites):
                # Tournament selection (k=3)
                p1 = pop[max(rng.choice(population, size=3, replace=False), key=lambda i: vals[i])]
                p2 = pop[max(rng.choice(population, size=3, replace=False), key=lambda i: vals[i])]
                child = np.where(rng.random(dimension) < 0.5, p1, p2).copy()
                # Bit-swap mutation to explore new feature combinations
                if rng.random() < 0.35:
                    on = np.flatnonzero(child)
                    off = np.flatnonzero(~child)
                    if on.size and off.size:
                        child[rng.choice(on)] = False
                        child[rng.choice(off)] = True
                children.append(repair(child))
            pop = elites + children
        return to_subset(best_mask)

    # Continuous-priority PSO mapped to exact top-k subsets
    positions = rng.normal(size=(population, dimension))
    velocity = np.zeros_like(positions)

    def subset_from_pos(pos):
        return [candidates[i] for i in np.argsort(pos)[-size:]]

    personal = positions.copy()
    best = np.array([score(subset_from_pos(p)) for p in personal])
    for step in range(iterations):
        inertia = 0.72 - 0.32 * (step / max(iterations - 1, 1))
        leader = personal[best.argmax()]
        velocity = (inertia * velocity
                    + 1.5 * rng.random(positions.shape) * (personal - positions)
                    + 1.5 * rng.random(positions.shape) * (leader - positions))
        positions = np.clip(positions + velocity, -5.0, 5.0)
        scores = np.array([score(subset_from_pos(p)) for p in positions])
        improved = scores > best
        personal[improved], best[improved] = positions[improved], scores[improved]
    return subset_from_pos(personal[best.argmax()])


def run_selection(budget):
    train = bounded(partition(2), budget["selection_sample"])
    valid = partition(3)
    names = [n for n in CONVENTIONAL if n in train.columns and train[n].nunique() > 1]
    pearson, spearman = (train[names].corr(method=method) for method in ("pearson", "spearman"))
    save_table("tables/pearson.csv", pearson, index=True)
    save_table("tables/spearman.csv", spearman, index=True)
    chi = chi_square(train, names)
    save_table("tables/chi_square.csv", chi)

    preprocess = make_pipeline(SimpleImputer(strategy="median"), SkewAwareScaler())
    x = pd.DataFrame(preprocess.fit_transform(train[names]), columns=names)
    v = pd.DataFrame(preprocess.transform(valid[names]), columns=names)
    y, vy = train.target.to_numpy(), valid.target.to_numpy()
    # Keep a bounded validation sample for inner wrapper search speed while scoring finals on full P3.
    v_search_df = bounded(valid, min(18000, len(valid)))
    v_search_idx = valid.window_id.isin(v_search_df.window_id).to_numpy()
    v_sub, vy_sub = v.iloc[v_search_idx], vy[v_search_idx]

    mi = mutual_info_classif(x, y, random_state=SEED)
    ranking = pd.Series(mi, index=names, name="mutual_information").sort_values(ascending=False)
    save_table("tables/mutual_information.csv", ranking.rename_axis("feature").reset_index())

    target_size = 12
    pool_size = min(24, len(names))
    candidates = correlation_filter(spearman, ranking.index, pool_size, max_corr=0.88, max_per_param=2)
    # Ensure at least several temporal dynamic features enter the wrapper/metaheuristic candidate pool
    dynamic_mi = [f for f in ranking.index if f.endswith(DYNAMIC_SUFFIXES) and f not in candidates]
    for f in dynamic_mi:
        if sum(c.endswith(DYNAMIC_SUFFIXES) for c in candidates) >= 6:
            break
        if all(abs(spearman.loc[f, prev]) < 0.88 for prev in candidates):
            candidates[-1] = f
            candidates = list(dict.fromkeys(candidates))

    records, fast_cache, full_cache = [], {}, {}

    def fast_score(columns):
        key = tuple(sorted(columns))
        if key not in fast_cache:
            model = classifier().fit(x[list(key)], y)
            fast_cache[key] = float(average_precision_score(vy_sub, model.predict_proba(v_sub[list(key)])[:, 1]))
        return fast_cache[key]

    def dual_score(columns):
        key = tuple(sorted(columns))
        if key not in full_cache:
            cols = list(key)
            lin = classifier().fit(x[cols], y)
            lin_ap = float(average_precision_score(vy, lin.predict_proba(v[cols])[:, 1]))
            tree = tree_probe().fit(x[cols], y)
            tree_ap = float(average_precision_score(vy, tree.predict_proba(v[cols])[:, 1]))
            full_cache[key] = (0.5 * (lin_ap + tree_ap), lin_ap, tree_ap)
        return full_cache[key]

    def experiment(method, choice):
        before = perf_counter()
        columns = list(choice())
        ap, lin_ap, tree_ap = dual_score(columns)
        n_params, n_dyn, max_corr = subset_diagnostics(columns, spearman)
        records.append(dict(
            method=method, features="|".join(columns), n_features=len(columns),
            unique_parameters=n_params, dynamic_features=n_dyn, max_abs_corr=max_corr,
            reduction=1 - len(columns) / len(names),
            linear_val_ap=lin_ap, tree_val_ap=tree_ap, validation_ap=ap,
            seconds=perf_counter() - before,
        ))

    experiment("All magnetic", lambda: names)
    experiment("Pearson filter", lambda: correlation_filter(pearson, ranking.index, target_size, max_corr=0.85))
    experiment("Spearman filter", lambda: correlation_filter(spearman, ranking.index, target_size, max_corr=0.85))
    experiment("Chi-square", lambda: correlation_filter(
        spearman, chi.loc[chi.p_value.notna(), "feature"].tolist(), target_size, max_corr=0.85))
    experiment("Mutual information", lambda: correlation_filter(spearman, ranking.index, target_size, max_corr=0.85, max_per_param=3))
    experiment("SFS", lambda: greedy_select(candidates, fast_score, target_size, True))
    experiment("SBS", lambda: greedy_select(candidates, fast_score, target_size, False))
    experiment("L1 logistic", lambda: x.columns[classifier("l1").fit(x, y).coef_[0] != 0])
    experiment("L2 coefficient ranking", lambda: correlation_filter(
        spearman, np.abs(pd.Series(classifier().fit(x, y).coef_[0], index=names)).sort_values(ascending=False).index,
        target_size, max_corr=0.85))

    et_imp = pd.Series(ExtraTreesClassifier(
        n_estimators=100, max_depth=10, n_jobs=budget["threads"], class_weight="balanced",
        random_state=SEED,
    ).fit(x, y).feature_importances_, index=names).sort_values(ascending=False)
    rf_imp = pd.Series(RandomForestClassifier(
        n_estimators=100, max_depth=10, n_jobs=budget["threads"], class_weight="balanced",
        random_state=SEED,
    ).fit(x, y).feature_importances_, index=names).sort_values(ascending=False)

    experiment("Extra Trees (unpruned)", lambda: et_imp.head(target_size).index)
    experiment("Extra Trees", lambda: correlation_filter(spearman, et_imp.index, target_size, max_corr=0.85))
    experiment("Random Forest", lambda: correlation_filter(spearman, rf_imp.index, target_size, max_corr=0.85))
    experiment("Genetic algorithm", lambda: optimize(candidates, fast_score, target_size, "GA"))
    experiment("Particle swarm", lambda: optimize(candidates, fast_score, target_size, "PSO"))

    leaderboard = pd.DataFrame(records).sort_values("validation_ap", ascending=False)
    save_table("tables/feature_selection.csv", leaderboard)
    # Feature stability here is cross-method consensus across bounded selectors.
    bounded_rows = [r for r in records if r["method"] not in {"All magnetic", "Extra Trees (unpruned)"}]
    consensus = Counter([n.split("__")[0] for row in bounded_rows for n in set(row["features"].split("|"))])
    save_table("tables/feature_consensus.csv", pd.DataFrame(consensus.most_common(),
                                                            columns=["parameter", "selected_feature_votes"]))

    eligible = leaderboard[
        leaderboard.n_features.between(6, 18) & ~leaderboard.method.isin({"All magnetic", "Extra Trees (unpruned)"})
    ]
    subset = eligible.iloc[0]
    selected = subset.features.split("|")
    save_json(DATA / "metadata" / "selected.json", {
        "method": subset.method,
        "features": selected,
        "inner_ap": float(subset.validation_ap),
        "linear_val_ap": float(subset.linear_val_ap),
        "tree_val_ap": float(subset.tree_val_ap),
        "unique_parameters": int(subset.unique_parameters),
        "dynamic_features": int(subset.dynamic_features),
        "max_abs_corr": float(subset.max_abs_corr),
    })

    pca = PCA(n_components=min(len(names), 32), random_state=SEED).fit(x)
    x_pca, v_pca = pca.transform(x), pca.transform(v)
    top = min(target_size, pca.n_components_)
    pca_lin = average_precision_score(vy, classifier().fit(x_pca[:, :top], y).predict_proba(v_pca[:, :top])[:, 1])
    pca_tree = average_precision_score(vy, tree_probe().fit(x_pca[:, :top], y).predict_proba(v_pca[:, :top])[:, 1])
    pca_score = 0.5 * (pca_lin + pca_tree)
    save_table("tables/pca_variance.csv", pd.DataFrame({
        "component": np.arange(1, pca.n_components_ + 1), "variance": pca.explained_variance_ratio_,
        "cumulative": pca.explained_variance_ratio_.cumsum(),
    }))
    save_table("tables/pca_loadings.csv", pd.DataFrame(pca.components_[:5].T, index=names,
                                                       columns=[f"PC{i}" for i in range(1, 6)]), index=True)
    save_table("tables/pca_projection.parquet",
               valid[["window_id", "target"]].assign(PC1=v_pca[:, 0], PC2=v_pca[:, 1])
               .sample(min(len(valid), budget["visualization_sample"]), random_state=SEED))
    save_table("tables/pca_comparison.csv", pd.DataFrame([
        {"inputs": f"First {top} components (Skew-Aware PCA)", "validation_ap": pca_score,
         "linear_val_ap": pca_lin, "tree_val_ap": pca_tree},
        {"inputs": subset.method, "validation_ap": float(subset.validation_ap),
         "linear_val_ap": float(subset.linear_val_ap), "tree_val_ap": float(subset.tree_val_ap)},
    ]))
    preprocessing_comparison(train, valid, selected, budget)
    print(f"Selected {len(selected)} features ({int(subset.unique_parameters)} params, "
          f"{int(subset.dynamic_features)} dynamic) by {subset.method}, "
          f"inner dual AP {subset.validation_ap:.4f} (lin {subset.linear_val_ap:.4f}, tree {subset.tree_val_ap:.4f})",
          flush=True)


def preprocessing_comparison(train, valid, names, budget):
    train = bounded(train, min(4000, budget["selection_sample"]))
    valid = bounded(valid, min(4000, budget["selection_sample"]))
    x, v = train[names].copy(), valid[names].copy()

    # Controlled 10% MCAR mask on validation summaries so imputation quality is genuinely measured.
    rng = np.random.default_rng(SEED)
    v_arr = v.to_numpy(dtype=float)
    mask = (rng.random(v_arr.shape) < 0.10) & np.isfinite(v_arr)
    v_masked = pd.DataFrame(np.where(mask, np.nan, v_arr), columns=names, index=v.index)

    results = []
    for label, preproc in [
        ("Mean + Standard", make_pipeline(SimpleImputer(strategy="mean"), StandardScaler())),
        ("Median + Standard", make_pipeline(SimpleImputer(strategy="median"), StandardScaler())),
        ("Median + Min-Max", make_pipeline(SimpleImputer(strategy="median"), MinMaxScaler())),
        ("Median + Robust", make_pipeline(SimpleImputer(strategy="median"), RobustScaler())),
        ("Median + Skew-Aware", make_pipeline(SimpleImputer(strategy="median"), SkewAwareScaler())),
        ("Skew-Aware + 5-NN", make_pipeline(SkewAwareScaler(), KNNImputer(n_neighbors=5))),
    ]:
        start = perf_counter()
        t = preproc.fit_transform(x)
        u = preproc.transform(v)
        u_masked = preproc.transform(v_masked)
        model = classifier().fit(t, train.target)
        natural_ap = float(average_precision_score(valid.target, model.predict_proba(u)[:, 1]))
        masked_ap = float(average_precision_score(valid.target, model.predict_proba(u_masked)[:, 1]))
        imp_rmse = float(np.sqrt(np.mean((u_masked[mask] - u[mask]) ** 2))) if mask.any() else 0.0
        results.append(dict(
            method=label, fit_windows=len(train), validation_windows=len(valid),
            missing_before=int(v.isna().sum().sum()), missing_after=int(np.isnan(u).sum()),
            scaled_median=float(np.median(u)), scaled_iqr=float(np.quantile(u, .75) - np.quantile(u, .25)),
            validation_ap=natural_ap, masked_10pct_ap=masked_ap, imputation_rmse=imp_rmse,
            seconds=perf_counter() - start,
        ))
    save_table("tables/preprocessing_comparison.csv", pd.DataFrame(results))
