"""Frozen historical prediction, calibration, slice error analysis, and paired ablation."""

import json
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
                             brier_score_loss, confusion_matrix, f1_score, matthews_corrcoef,
                             precision_recall_curve, precision_score, recall_score, roc_auc_score,
                             roc_curve)
from sklearn.model_selection import GroupKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from .common import DATA, MODELS, atomic, save_json, save_table
from .patterns import RULE_PATH, pattern_features
from .protocol import SEED, bounded, partition
from .regimes import REGIME_PATH, regime_features
from .transforms import SkewAwareScaler

ABLATION = ("Model A · Conventional", "Model B · Patterns", "Model C · Integrated")
REGISTRY = MODELS / "registry.json"


def score_model(model, x):
    if hasattr(model, "predict_proba"):
        return model.predict_proba(x)[:, 1]
    return np.asarray(model.decision_function(x))


def _score_to_logit(scores, is_margin=False):
    s = np.asarray(scores, dtype=float)
    if is_margin:
        return s.reshape(-1, 1)
    clipped = np.clip(s, 1e-6, 1.0 - 1e-6)
    return np.log(clipped / (1.0 - clipped)).reshape(-1, 1)


def fit_platt_calibrator(scores, y, is_margin=False):
    """Fit 1D Platt/sigmoid probability calibration on validation scores."""
    feats = _score_to_logit(scores, is_margin=is_margin)
    if np.unique(feats).size < 2 or len(np.unique(y)) < 2:
        return None
    return LogisticRegression(C=1e4, solver="lbfgs", max_iter=200).fit(feats, y)


def apply_calibrator(calibrator, scores, is_margin=False, fallback_rate=0.02):
    if calibrator is None:
        return np.full(len(scores), float(fallback_rate), dtype=float)
    feats = _score_to_logit(scores, is_margin=is_margin)
    return calibrator.predict_proba(feats)[:, 1]


def oof_calibrated_scores(scores, y, groups, is_margin=False):
    """HARP-grouped out-of-fold Platt calibration on validation for honest validation Brier/BSS."""
    out = np.zeros(len(y), dtype=float)
    n_splits = min(5, int(pd.Series(groups).nunique()))
    if n_splits < 2:
        cal = fit_platt_calibrator(scores, y, is_margin=is_margin)
        return apply_calibrator(cal, scores, is_margin=is_margin, fallback_rate=float(np.mean(y)))
    gkf = GroupKFold(n_splits=n_splits)
    for tr, va in gkf.split(scores, y, groups=groups):
        cal = fit_platt_calibrator(scores[tr], y[tr], is_margin=is_margin)
        out[va] = apply_calibrator(cal, scores[va], is_margin=is_margin, fallback_rate=float(np.mean(y[tr])))
    return out


def validation_threshold(y, scores):
    fpr, tpr, thresholds = roc_curve(y, scores, drop_intermediate=False)
    skill = tpr - fpr
    # The final threshold wins ties. Infinite represents predicting all-negative.
    best = np.flatnonzero(np.isclose(skill, skill.max(), atol=1e-12, rtol=0))[-1]
    return float(thresholds[best]), float(skill[best])


def validation_hss_threshold(y, scores):
    """Select the precision-aware operating threshold maximizing Heidke Skill Score (HSS)."""
    y_arr = np.asarray(y, dtype=int)
    s_arr = np.asarray(scores, dtype=float)
    order = np.argsort(s_arr, kind="stable")[::-1]
    y_sorted = y_arr[order]
    s_sorted = s_arr[order]
    distinct = np.r_[np.flatnonzero(np.diff(s_sorted) != 0), len(s_sorted) - 1]
    tp = np.cumsum(y_sorted)[distinct].astype(float)
    pred_pos = (distinct + 1).astype(float)
    fp = pred_pos - tp
    total_pos = float(y_sorted.sum())
    total_neg = float(len(y_sorted) - total_pos)
    fn = total_pos - tp
    tn = total_neg - fp
    denom = (tp + fn) * (fn + tn) + (tp + fp) * (fp + tn)
    hss = np.where(denom > 0, 2.0 * (tp * tn - fp * fn) / denom, 0.0)
    best = int(np.argmax(hss))
    return float(s_sorted[distinct[best]]), float(hss[best])


def hss_from_counts(tp, fp, fn, tn):
    denom = float(tp + fn) * float(fn + tn) + float(tp + fp) * float(fp + tn)
    return (2.0 * (float(tp) * float(tn) - float(fp) * float(fn)) / denom) if denom > 0 else 0.0


def evaluate(y, scores, threshold, hss_threshold=None, calibrated=None):
    y_arr = np.asarray(y, dtype=int)
    predicted = scores >= threshold
    tn, fp, fn, tp = confusion_matrix(y_arr, predicted, labels=[0, 1]).ravel()
    hss = hss_from_counts(tp, fp, fn, tn)
    out = dict(
        accuracy=accuracy_score(y_arr, predicted),
        balanced_accuracy=balanced_accuracy_score(y_arr, predicted),
        precision=precision_score(y_arr, predicted, zero_division=0),
        recall=recall_score(y_arr, predicted, zero_division=0),
        f1=f1_score(y_arr, predicted, zero_division=0),
        mcc=matthews_corrcoef(y_arr, predicted),
        roc_auc=roc_auc_score(y_arr, scores),
        average_precision=average_precision_score(y_arr, scores),
        tss=tp / (tp + fn) - fp / (fp + tn),
        hss=hss,
        tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp),
    )
    if hss_threshold is not None:
        h_pred = scores >= hss_threshold
        htn, hfp, hfn, htp = confusion_matrix(y_arr, h_pred, labels=[0, 1]).ravel()
        out.update(
            hss_threshold=float(hss_threshold),
            hss_at_hss=hss_from_counts(htp, hfp, hfn, htn),
            precision_at_hss=precision_score(y_arr, h_pred, zero_division=0),
            recall_at_hss=recall_score(y_arr, h_pred, zero_division=0),
            f1_at_hss=f1_score(y_arr, h_pred, zero_division=0),
            tss_at_hss=htp / (htp + hfn) - hfp / (hfp + htn),
        )
    if calibrated is not None:
        clim = float(np.mean(y_arr))
        brier_clim = clim * (1.0 - clim)
        brier_cal = float(brier_score_loss(y_arr, np.clip(calibrated, 0.0, 1.0)))
        bss_cal = 1.0 - brier_cal / brier_clim if brier_clim > 0 else 0.0
        out.update(brier_calibrated=brier_cal, bss_calibrated=bss_cal)
    return out


def score_curves(y, scores, calibrated=None):
    fpr, tpr, _ = roc_curve(y, scores)
    precision, recall, thresholds = precision_recall_curve(y, scores)
    for name, xs, ys in [("ROC", fpr, tpr), ("PR", recall, precision)]:
        index = np.unique(np.linspace(0, len(xs) - 1, min(900, len(xs)), dtype=int))
        yield pd.DataFrame({"curve": name, "x": xs[index], "y": ys[index]})
    ranked = np.argsort(scores, kind="stable")[::-1]
    true = np.cumsum(np.asarray(y)[ranked])
    cut = np.searchsorted(-np.asarray(scores)[ranked], -thresholds, side="right")
    tp = true[cut - 1].astype(float)
    fp = (cut - tp).astype(float)
    total_pos = float(true[-1])
    total_neg = float(len(y) - total_pos)
    fn = total_pos - tp
    tn = total_neg - fp
    tpr_c, fpr_c = tp / total_pos, fp / total_neg
    yield pd.DataFrame({"curve": "Threshold TSS", "x": thresholds, "y": tpr_c - fpr_c})
    denom = (tp + fn) * (fn + tn) + (tp + fp) * (fp + tn)
    hss_c = np.where(denom > 0, 2.0 * (tp * tn - fp * fn) / denom, 0.0)
    yield pd.DataFrame({"curve": "Threshold HSS", "x": thresholds, "y": hss_c})
    if calibrated is not None and np.unique(calibrated).size > 2:
        prob_true, prob_pred = calibration_curve(y, np.clip(calibrated, 0.0, 1.0), n_bins=10, strategy="quantile")
        yield pd.DataFrame({"curve": "Calibration", "x": prob_pred, "y": prob_true})


def input_frame(frame, selected, pattern_bundle=None, regime_bundle=None):
    missing = set(selected) - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required input columns: {', '.join(sorted(missing))}")
    inputs = frame[selected].apply(pd.to_numeric, errors="raise").replace([np.inf, -np.inf], np.nan)
    if pattern_bundle is not None:
        inputs = inputs.join(pattern_features(frame, pattern_bundle))
    if regime_bundle is not None:
        inputs = inputs.join(regime_features(frame, regime_bundle))
    return inputs


def load_artifact(entry):
    path = MODELS / entry["file"]
    if not path.is_file():
        raise FileNotFoundError(f"Model artifact is missing: {path.name}")
    return joblib.load(path)


def predict_historical(frame, artifact, pattern_bundle=None, regime_bundle=None):
    variant = artifact["variant"]
    if variant >= 1 and pattern_bundle is None:
        raise ValueError("Frozen pattern artifact is required")
    if variant >= 2 and regime_bundle is None:
        raise ValueError("Frozen regime artifact is required")
    inputs = input_frame(frame, artifact["selected"],
                         pattern_bundle if variant >= 1 else None, regime_bundle if variant >= 2 else None)
    scores = score_model(artifact["pipeline"], inputs)
    return scores, scores >= artifact["threshold"]


def make_xgb(budget, weight=1.0, max_depth=3, min_child_weight=15, reg_lambda=8.0,
             colsample_bytree=0.8, learning_rate=0.05):
    return XGBClassifier(
        n_estimators=budget["trees"], max_depth=max_depth, min_child_weight=min_child_weight,
        learning_rate=learning_rate, subsample=0.8, colsample_bytree=colsample_bytree,
        reg_lambda=reg_lambda, reg_alpha=1.0, scale_pos_weight=weight,
        n_jobs=budget["threads"], tree_method="hist", device="cpu", random_state=SEED,
        eval_metric="logloss",
    )


def tune_xgboost(x_train, y_train, x_val, y_val, ratio, budget):
    """Regularized XGBoost grid search strictly on Partition 2-3 -> Partition 4 (conventional inputs)."""
    sqrt_ratio = float(round(np.sqrt(ratio), 2))
    grid = [
        dict(weight=1.0, max_depth=3, min_child_weight=12, reg_lambda=5.0, colsample_bytree=0.8),
        dict(weight=1.0, max_depth=3, min_child_weight=20, reg_lambda=12.0, colsample_bytree=0.7),
        dict(weight=1.0, max_depth=4, min_child_weight=15, reg_lambda=8.0, colsample_bytree=0.8),
        dict(weight=sqrt_ratio, max_depth=3, min_child_weight=15, reg_lambda=8.0, colsample_bytree=0.8),
        dict(weight=sqrt_ratio, max_depth=3, min_child_weight=25, reg_lambda=15.0, colsample_bytree=0.7),
        dict(weight=sqrt_ratio, max_depth=4, min_child_weight=20, reg_lambda=12.0, colsample_bytree=0.8),
        dict(weight=float(ratio), max_depth=3, min_child_weight=20, reg_lambda=12.0, colsample_bytree=0.7),
    ]
    rows = []
    best_cfg, best_ap = None, -1.0
    for cfg in grid:
        pipe = make_pipeline(
            SimpleImputer(strategy="median", keep_empty_features=True),
            SkewAwareScaler(),
            make_xgb(budget, **cfg),
        )
        t0 = perf_counter()
        pipe.fit(x_train, y_train)
        sec = perf_counter() - t0
        s = score_model(pipe, x_val)
        ap = float(average_precision_score(y_val, s))
        _, tss = validation_threshold(y_val, s)
        _, hss = validation_hss_threshold(y_val, s)
        rows.append(dict(**cfg, validation_ap=ap, validation_tss=tss, validation_hss=hss, seconds=sec))
        if ap > best_ap:
            best_ap = ap
            best_cfg = cfg
    save_table("metrics/xgb_tuning.csv", pd.DataFrame(rows).sort_values("validation_ap", ascending=False))
    return best_cfg


def compute_slice_analysis(test_frame, scores_df, model_names, thresholds, hss_thresholds):
    """Evaluate held-out test performance across flare class, limb angle, and solar-cycle year."""
    base = test_frame[["window_id", "target", "flare_class", "issue", "HC_ANGLE__mean"]].copy()
    base["year"] = base.issue.dt.year.astype(str)
    hc = base["HC_ANGLE__mean"]
    base["limb_band"] = np.select(
        [hc < 45, (hc >= 45) & (hc < 65), hc >= 65],
        ["Disk center (<45°)", "Mid-disk (45°–65°)", "Near limb (≥65°)"],
        default="Unknown",
    )
    rows = []
    for model in model_names:
        sub = scores_df[scores_df.model == model][["window_id", "score", "calibrated_probability"]]
        merged = base.merge(sub, on="window_id", validate="one_to_one")
        thr = thresholds[model]
        hthr = hss_thresholds[model]
        for slice_type, col in [("Flare class", "flare_class"), ("Limb angle", "limb_band"), ("Solar-cycle year", "year")]:
            for val, grp in merged.groupby(col, sort=True):
                y = grp.target.to_numpy(dtype=int)
                s = grp.score.to_numpy(dtype=float)
                pred_tss = s >= thr
                pred_hss = s >= hthr
                n = len(y)
                pos = int(y.sum())
                rec_tss = float(pred_tss[y == 1].mean()) if pos else np.nan
                rec_hss = float(pred_hss[y == 1].mean()) if pos else np.nan
                fpr_tss = float(pred_tss[y == 0].mean()) if pos < n else np.nan
                fpr_hss = float(pred_hss[y == 0].mean()) if pos < n else np.nan
                ap = float(average_precision_score(y, s)) if 0 < pos < n else np.nan
                hss = hss_from_counts(
                    int((pred_hss & (y == 1)).sum()), int((pred_hss & (y == 0)).sum()),
                    int((~pred_hss & (y == 1)).sum()), int((~pred_hss & (y == 0)).sum()),
                ) if 0 < pos < n else np.nan
                rows.append(dict(
                    model=model, slice_type=slice_type, slice_value=str(val),
                    windows=n, positives=pos, prevalence=pos / n if n else 0.0,
                    average_precision=ap, recall_tss=rec_tss, fpr_tss=fpr_tss,
                    recall_hss=rec_hss, fpr_hss=fpr_hss, hss_at_hss=hss,
                ))
    save_table("metrics/slice_analysis.csv", pd.DataFrame(rows))


def run_prediction(budget):
    selected = json.loads((DATA / "metadata" / "selected.json").read_text(encoding="utf-8"))["features"]
    pattern_bundle, regime_bundle = joblib.load(RULE_PATH), joblib.load(REGIME_PATH)
    train = pd.concat([partition(2), partition(3)], ignore_index=True)
    valid = partition(4)
    x = input_frame(train, selected, pattern_bundle, regime_bundle)
    v = input_frame(valid, selected, pattern_bundle, regime_bundle)
    y, vy = train.target.to_numpy(), valid.target.to_numpy()
    pattern_cols = [name for name in x if name.startswith(("rule_", "sequence_"))]
    if not pattern_cols:
        raise ValueError("The ablation requires discovered magnetic patterns")
    sets = [selected, selected + pattern_cols, list(x)]
    ratio = (len(y) - y.sum()) / y.sum()

    sample_score = bounded(train, budget["expensive_sample"]).window_id
    sample_ids = np.flatnonzero(train.window_id.isin(sample_score))
    under = np.random.default_rng(SEED).choice(np.flatnonzero(y == 0), int(y.sum()) * 4, replace=False)
    under_ids = np.sort(np.r_[under, np.flatnonzero(y == 1)])

    logistic = lambda weight: LogisticRegression(
        solver="liblinear", C=0.25, class_weight=weight, max_iter=500, random_state=SEED,
    )
    tuned_cfg = tune_xgboost(x[selected], y, v[selected], vy, ratio, budget)
    weight_desc = ("none" if tuned_cfg["weight"] == 1.0
                   else f"scale_pos_weight={tuned_cfg['weight']:.2f}")

    models = [
        ("Majority class", DummyClassifier(strategy="most_frequent"), None, "baseline"),
        ("Logistic regression", logistic("balanced"), None, "class weighting"),
        ("Logistic · Unweighted", logistic(None), None, "none"),
        ("Logistic · Undersampled", logistic(None), under_ids, "1:4 training undersampling"),
        ("LDA", LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto"), None, "empirical priors"),
        ("KNN", KNeighborsClassifier(n_neighbors=25, weights="distance", n_jobs=budget["threads"]),
         sample_ids, "HARP-grouped subset"),
        ("Decision tree", DecisionTreeClassifier(max_depth=7, min_samples_leaf=45, random_state=SEED,
                                                 class_weight="balanced"), None, "class weighting"),
        ("Random forest", RandomForestClassifier(n_estimators=budget["trees"], max_depth=10,
                                                 min_samples_leaf=10, random_state=SEED,
                                                 n_jobs=budget["threads"], class_weight="balanced_subsample"),
         None, "class weighting"),
        ("SVM", SVC(C=1.5, kernel="rbf", class_weight="balanced", cache_size=450),
         sample_ids, "class weighting + HARP-grouped subset"),
        ("XGBoost · Unweighted", make_xgb(budget, weight=1.0), None, "none"),
        ("XGBoost · Tuned", make_xgb(budget, **tuned_cfg), None, weight_desc),
    ]
    metrics, curves, predictions, entries, fitted = [], [], [], {}, {}

    def fit(label, classifier, ids, strategy, variant=0):
        cols = sets[variant]
        fit_x, fit_y = (x[cols], y) if ids is None else (x[cols].iloc[ids], y[ids])
        pipeline = make_pipeline(
            SimpleImputer(strategy="median", keep_empty_features=True),
            SkewAwareScaler(),
            classifier,
        )
        started = perf_counter()
        pipeline.fit(fit_x, fit_y)
        seconds = perf_counter() - started
        scores = score_model(pipeline, v[cols])
        is_dummy = isinstance(classifier, DummyClassifier)
        is_margin = isinstance(classifier, SVC)
        threshold = 0.5 if is_dummy else validation_threshold(vy, scores)[0]
        hss_thr = 0.5 if is_dummy else validation_hss_threshold(vy, scores)[0]
        calibrator = None if is_dummy else fit_platt_calibrator(scores, vy, is_margin=is_margin)
        val_cal = (np.full(len(vy), float(vy.mean())) if is_dummy
                   else oof_calibrated_scores(scores, vy, valid.harp.to_numpy(), is_margin=is_margin))
        stats = evaluate(vy, scores, threshold, hss_threshold=hss_thr, calibrated=val_cal)
        filename = f"classifier_{len(entries):02}.joblib"
        artifact = dict(
            pipeline=pipeline, calibrator=calibrator, is_margin=is_margin,
            variant=variant, selected=selected, columns=cols,
            threshold=threshold, hss_threshold=hss_thr,
        )
        atomic(MODELS / filename, lambda p: joblib.dump(artifact, p, compress=2))
        entry = dict(
            file=filename, input_variant=variant, fit_windows=len(fit_y), fit_positives=int(fit_y.sum()),
            threshold=threshold, hss_threshold=hss_thr, fit_seconds=seconds, imbalance=strategy,
            score_kind="decision margin" if is_margin else "model score",
            calibrated=not is_dummy,
        )
        entries[label] = entry
        fitted[label] = (artifact, entry, scores, val_cal, stats)
        print(f"{label}: val AP {stats['average_precision']:.4f} | TSS {stats['tss']:.3f} | "
              f"HSS@HSS {stats['hss_at_hss']:.3f} | BSS {stats['bss_calibrated']:.3f} ({seconds:.1f}s)", flush=True)

    for label, classifier, ids, strategy in models:
        fit(label, classifier, ids, strategy)
    for variant, label in enumerate(ABLATION):
        fit(label, make_xgb(budget, **tuned_cfg), None, weight_desc, variant)

    best = max(fitted, key=lambda name: fitted[name][4]["average_precision"])
    save_json(REGISTRY, {"best_validation": best, "models": entries, "ablation": list(ABLATION),
                         "tuned_xgb_params": tuned_cfg})

    # Test labels are loaded for evaluation only after all variants, calibrators, and thresholds are fixed.
    test = partition(5)
    t = input_frame(test, selected, pattern_bundle, regime_bundle)
    ty = test.target.to_numpy()
    extra_cols = [c for c in ("HC_ANGLE__mean",) if c in test.columns and c not in selected]
    save_table("predictions/test_context.parquet", test[
        ["window_id", "harp", "start", "last", "issue", "prediction_end", "target", "flare_class",
         "magnitude", "event_id", "verification", "trusted_points", *extra_cols, *selected]
    ].join(t.drop(columns=selected)))

    # Parallel linear (LDA) paired ablation to verify mined-feature value on the linear family too.
    lin_rows = []
    for variant, label in enumerate(("LDA A · Conventional", "LDA B · Patterns", "LDA C · Integrated")):
        cols = sets[variant]
        pipe = make_pipeline(
            SimpleImputer(strategy="median", keep_empty_features=True),
            SkewAwareScaler(),
            LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto"),
        ).fit(x[cols], y)
        vs, ts = score_model(pipe, v[cols]), score_model(pipe, t[cols])
        thr = validation_threshold(vy, vs)[0]
        hthr = validation_hss_threshold(vy, vs)[0]
        cal = fit_platt_calibrator(vs, vy)
        vcal = oof_calibrated_scores(vs, vy, valid.harp.to_numpy())
        tcal = apply_calibrator(cal, ts, fallback_rate=float(vy.mean()))
        for sp, actual, sc, cl in [("Validation", vy, vs, vcal), ("Test", ty, ts, tcal)]:
            lin_rows.append(dict(model=label, split=sp, n_features=len(cols),
                                 **evaluate(actual, sc, thr, hss_threshold=hthr, calibrated=cl)))
    save_table("metrics/linear_ablation.csv", pd.DataFrame(lin_rows))

    thresholds_map, hss_thresholds_map = {}, {}
    for label, (artifact, entry, valid_score, valid_cal, stats) in fitted.items():
        threshold = artifact["threshold"]
        hss_thr = artifact["hss_threshold"]
        thresholds_map[label] = threshold
        hss_thresholds_map[label] = hss_thr
        test_score = score_model(artifact["pipeline"], t[artifact["columns"]])
        test_cal = apply_calibrator(artifact["calibrator"], test_score,
                                    is_margin=artifact["is_margin"], fallback_rate=float(vy.mean()))
        for split, frame, actual, scores, cal_probs, results in [
            ("Validation", valid, vy, valid_score, valid_cal, stats),
            ("Test", test, ty, test_score, test_cal,
             evaluate(ty, test_score, threshold, hss_threshold=hss_thr, calibrated=test_cal)),
        ]:
            metrics.append(dict(
                model=label, split=split, threshold=threshold, n_windows=len(actual),
                prevalence=np.mean(actual), **results,
                **{k: entry[k] for k in ("fit_windows", "fit_positives", "imbalance", "fit_seconds")},
            ))
            for curve in score_curves(actual, scores, calibrated=cal_probs):
                cname = curve.curve.iat[0]
                if cname in {"Threshold TSS", "Threshold HSS"}:
                    if split == "Test":
                        continue
                    anchor = threshold if cname == "Threshold TSS" else hss_thr
                    if len(curve) > 1200:
                        i = np.unique(np.linspace(0, len(curve) - 1, 1199, dtype=int))
                        curve = pd.concat([curve.iloc[i], curve.iloc[(curve.x - anchor).abs().argmin():][:1]]) \
                            .drop_duplicates().sort_values("x")
                curves.append(curve.assign(model=label, split=split))
            if split == "Test":
                predictions.append(pd.DataFrame({
                    "window_id": frame.window_id, "model": label,
                    "score": scores, "calibrated_probability": test_cal,
                    "predicted": scores >= threshold, "predicted_hss": scores >= hss_thr,
                }))
    outcome = pd.DataFrame(metrics)
    save_table("metrics/classification.csv", outcome)
    save_table("metrics/ablation.csv", outcome[outcome.model.isin(ABLATION)])
    save_table("metrics/curves.parquet", pd.concat(curves, ignore_index=True))
    scores_table = pd.concat(predictions, ignore_index=True)
    save_table("predictions/test_scores.parquet", scores_table)
    slice_models = list(dict.fromkeys([best, *ABLATION]))
    compute_slice_analysis(test, scores_table, slice_models, thresholds_map, hss_thresholds_map)
    print(f"Model comparison complete. Best validation average precision: {best}", flush=True)
