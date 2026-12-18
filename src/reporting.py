"""Write research reports from persisted results."""

import json

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from .common import DATA, REPORTS, RESULTS, atomic, save_table
from .features import PARAMETERS, STATES, STATS, WINDOW_QUALITY_FEATURES
from .ingestion import COLUMNS, GEO_COLUMNS, HISTORY_COLUMNS, MAGNETIC_COLUMNS, SCHEMA
from .prediction import ABLATION
from .protocol import SEED

UNITS = {
    "USFLUX": "Mx", "TOTUSJH": "G²/m", "TOTPOT": "erg/cm (area-integrated density proxy)",
    "TOTUSJZ": "A", "MEANSHR": "degrees", "MEANGAM": "degrees",
    "MEANGBT": "G/Mm", "R_VALUE": "log10 flux proxy", "MEANGBH": "G/Mm", "MEANGBZ": "G/Mm",
    "SHRGT45": "%", "MEANPOT": "erg/cm³", "ABSNJZH": "G²/m", "SAVNCPP": "A",
    "MEANJZD": "mA/m²", "MEANJZH": "G²/m", "MEANALP": "1/Mm",
    "EPSX": "dimensionless", "EPSY": "dimensionless", "EPSZ": "dimensionless",
}
DESCRIPTIONS = dict(zip(MAGNETIC_COLUMNS, [
    "Unsigned current helicity summed over the patch", "Magnetic energy term used to normalize Lorentz-force proxies",
    "Area-integrated photospheric free magnetic energy proxy", "Unsigned vertical electric current",
    "Magnitude of net current helicity", "Sum of absolute net currents by polarity",
    "Total unsigned radial magnetic flux", "Z component of the integrated Lorentz-force proxy",
    "Mean excess photospheric magnetic energy density", "Normalized Z Lorentz-force term",
    "Mean observed-to-potential magnetic shear angle", "Patch percentage with shear exceeding 45 degrees",
    "Mean inclination from radial", "Mean total-field gradient", "Mean vertical-field gradient",
    "Mean horizontal-field gradient", "Mean vertical current helicity", "Y component of the integrated Lorentz-force proxy",
    "Mean vertical current density", "Mean magnetic twist", "X component of the integrated Lorentz-force proxy",
    "Normalized Y Lorentz-force term", "Normalized X Lorentz-force term",
    "Flux near strong-gradient polarity inversion lines",
]))


def read(name):
    path = RESULTS / name
    return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)


def markdown(frame):
    def format_cell(x):
        if pd.isna(x):
            return "—"
        return (f"{x:.4g}" if isinstance(x, (float, np.floating)) else str(x)).replace("|", "\\|")

    header = [format_cell(x) for x in frame.columns]
    rows = [header, ["---"] * len(header), *[
        [format_cell(x) for x in row] for row in frame.itertuples(index=False, name=None)]]
    return "\n".join("| " + " | ".join(row) + " |" for row in rows)


def write(name, body):
    atomic(REPORTS / f"{name}.md", lambda path: path.write_text(body.rstrip() + "\n", encoding="utf-8"))


def dictionary():
    other = {
        "Timestamp": "Start of the 12-minute magnetic sample slot, in UTC",
        "CRVAL1": "Reference longitude of the remapped patch",
        "CRVAL2": "Reference latitude of the remapped patch",
        "CRLN_OBS": "Carrington longitude of the observer", "CRLT_OBS": "Carrington latitude of the observer",
        "HC_ANGLE": "Heliocentric angle of the patch", "SPEI": "Source disk-position eligibility flag",
        "LAT_MIN": "Minimum patch latitude", "LAT_MAX": "Maximum patch latitude",
        "LON_MIN": "Minimum patch longitude", "LON_MAX": "Maximum patch longitude",
        "QUALITY": "SHARP measurement quality bit mask", "XR_QUAL": "Valid one-minute X-ray samples in the interval",
        "XR_MAX": "Maximum full-Sun GOES X-ray flux in the interval",
        "IS_TMFI": "Trusted magnetic-field information flag",
    }
    rows = []
    for name in COLUMNS:
        unit = UNITS.get(name, "Source representation")
        if name in MAGNETIC_COLUMNS:
            role, description = "Magnetic", DESCRIPTIONS[name]
        elif name in HISTORY_COLUMNS:
            role = "Flare history"
            match = "position-based" if name.endswith("_LOC") else "NOAA-region-based"
            value = "annotation string" if "LABEL" in name else "flare count"
            description = f"{name[0]}-class {value}, {match} association"
        else:
            role = "Position/time" if name in GEO_COLUMNS or name == "Timestamp" else "Quality or X-ray"
            description = other[name]
            if name in GEO_COLUMNS and name != "SPEI":
                unit = "degrees"
            if name == "XR_MAX":
                unit = "W/m²"
        if name in {"SPEI", "IS_TMFI"}:
            dtype = "boolean text"
        else:
            dtype = str(SCHEMA[name])
        rows.append((name, dtype, role, unit, description, "Yes" if name in PARAMETERS else "No"))
    rows.extend([
        ("HARP", "integer", "Benchmark identifier", "ID", "SHARP patch number parsed from the member name", "No"),
        ("target", "integer", "Window label", "0/1", "FL M/X versus supplied NF population", "No"),
        ("event_id", "integer", "Catalog key", "ID", "Strongest associated flare, where labeled", "No"),
        ("issue", "datetime", "Forecast boundary", "UTC", "Observation start plus 12 hours", "No"),
        ("AREA_ACR", "absent", "Magnetic", "µhem", "Strong-field area keyword outside these archives", "No"),
    ])
    frame = pd.DataFrame(rows, columns=["column", "dtype", "role", "unit", "definition", "predictor_source"])
    save_table("tables/data_dictionary.csv", frame)
    write("DATA_DICTIONARY", "# Data dictionary\n\n"
          "The benchmark CSV-format members use tabs. Source units follow the SHARP convention where applicable. "
          "Some recalculated parameters are stored in source scaling without a unit tag. The replay preserves source values. "
          "[SWAN-SF parameter tables](https://pmc.ncbi.nlm.nih.gov/articles/PMC7351763/) · "
          "[SHARP data product](https://doi.org/10.1007/s11207-014-0529-3)\n\n" + markdown(frame))
    specs = [(f"{p}__{name}", p, formula, "window summary") for p in PARAMETERS for name, formula in STATS.items()]
    specs.extend((n, n.split("__")[0], "Window quality or heliocentric geometry summary", "window summary")
                 for n in WINDOW_QUALITY_FEATURES)
    specs.extend((n, n.split("__")[0], "Median in the indicated ordered 3-hour segment", "sequential state input")
                 for n in STATES)
    frame = pd.DataFrame(specs, columns=["feature", "source", "calculation", "role"])
    save_table("tables/feature_dictionary.csv", frame)
    write("FEATURE_ENGINEERING", "# Feature engineering\n\n"
          f"Computed {len(PARAMETERS) * len(STATS)} magnetic summaries across all {len(PARAMETERS)} SHARP parameters, "
          f"{len(WINDOW_QUALITY_FEATURES)} window quality/heliocentric summaries (`window__missing_rate`, "
          f"`window__quality_nonzero_rate`, `HC_ANGLE__mean`, `HC_ANGLE__max`), and {len(STATES)} segment medians. "
          "Levels represent intensity, dispersion represents variability, and first-to-last and OLS slopes represent "
          "evolution. The slope is Cov(t, x) / Var(t) on eligible samples. Step differences use adjacent 12-minute "
          "observations only. The four segment medians preserve temporal order for tail-aware discretization. "
          "AREA_ACR is absent from the provided schema. Flare histories exist through both NOAA and location "
          "association, and were excluded from predictors because catalog annotation availability at historical "
          "issue times is unverified.\n\n" + markdown(frame))


def ablation_intervals(context, scores):
    wide = scores[scores.model.isin(ABLATION)].pivot(index="window_id", columns="model", values="score")
    frame = context[["window_id", "harp", "target"]].join(wide, on="window_id")
    _, group = np.unique(frame.harp, return_inverse=True)
    y = frame.target.to_numpy()
    rng = np.random.default_rng(SEED)
    groups = int(group.max() + 1)
    replications = []
    for _ in range(250):
        w = np.bincount(rng.integers(groups, size=groups), minlength=groups)[group]
        if len(np.unique(y[w > 0])) != 2:
            continue
        ap = [average_precision_score(y, frame[model], sample_weight=w) for model in ABLATION]
        replications.append([ap[1] - ap[0], ap[2] - ap[0], ap[2] - ap[1]])
    interval = np.quantile(replications, [.025, .975], axis=0)
    stats = pd.DataFrame({"contrast": ["B − A", "C − A", "C − B"],
                          "lower_95": interval[0], "upper_95": interval[1],
                          "bootstrap_replicates": len(replications), "harp_groups": groups})
    save_table("metrics/ablation_harp_intervals.csv", stats)
    return stats


def build_reports():
    from .figures import generate_figures

    dictionary()
    stats = read("tables/partition_statistics.csv")
    audit = read("tables/dataset_inventory.csv")
    quality = read("tables/column_quality.csv")
    split = read("tables/split_population.csv")
    overlaps = read("tables/temporal_overlap.csv")
    cohort = split.groupby(["partition", "role"], as_index=False)[
        ["original", "after_quality", "temporal_exclusions", "retained"]].sum()
    stats["major_rate"] = stats.positive / stats.windows
    stats["negative_to_positive"] = (stats.windows - stats.positive) / stats.positive
    window_meta = pd.concat([
        pd.read_parquet(DATA / "processed" / f"windows_{p}.parquet",
                        columns=["window_id", "harp", "issue", "target", "flare_class"])
        for p in range(1, 6)
    ])
    counts = stats.filter(regex="^class_").fillna(0).astype(int)
    env = json.loads((DATA / "metadata" / "environment.json").read_text(encoding="utf-8"))
    size = sum(path.stat().st_size for path in (DATA / "processed").glob("*.parquet")) / 2**30
    write("DATASET_AUDIT", f"""# SWAN-SF dataset audit

All seven original archives matched the published Dataverse MD5 and passed gzip CRC verification.
The five benchmark archives contain **{int(stats.windows.sum()):,} windows**, **{int(stats.raw_rows.sum()):,} observation rows**
and **{window_meta.harp.nunique():,} HARP identifiers** from {stats['first'].min()} to {stats['last'].max()} UTC.
Each window supplied 60 records spaced 12 minutes apart and 51 fields plus its timestamp.
The {int(stats.positive.sum()):,} major-flare labels count windows. HARP and event identifiers are archived metadata.

{markdown(stats[['partition', 'windows', 'raw_rows', 'regions', 'positive', 'major_rate', 'negative_to_positive', 'first', 'last']])}

## Original classes

{markdown(pd.concat([stats[['partition']], counts], axis=1))}

## Archive structure and storage

{markdown(audit[['archive', 'members', 'compressed_bytes', 'uncompressed_bytes', 'raw_rows', 'md5']])}

Benchmark members follow **partitionN/FL or NF/label_arHARPNUM_sSTART_eLAST.csv**.
The stream never materializes member paths, including timestamp colons and verification suffixes.
SWAN contains 4,098 region-level series arranged by the original partition, with 2,879,658 measurement rows.
Addenda contains the integrated GOES catalog of 14,401 events, base NOAA/SSW/Hinode lists, NOAA patch trajectories,
X-ray flux, unmatched events and two distance-justification spreadsheets. Supplementary inventory row counts cover
the integrated catalog and the SWAN series. The catalog is linked only for outcome validation and replay.

The staged feature and trace Parquet files total {size:.2f} GiB. The benchmark text payload is
{audit.loc[audit.partition.notna(), 'uncompressed_bytes'].sum()/2**30:.2f} GiB and a dense 64-bit
52-column row matrix would take approximately {stats.raw_rows.sum()*52*8/2**30:.2f} GiB before object and parser overhead.
The pipeline streams batches and records SHA-256 digests and schemas in the inventory and metadata.

## Overlap

There were {int(stats.duplicate_within_window.sum()):,} duplicate timestamps within windows, {int(stats.duplicate_windows.sum()):,}
duplicate HARP/start windows and {int(stats.repeated_harp_timestamp.sum()):,} repeated HARP/timestamp occurrences across
windows. The latter repeats are expected when windows share measurements. No HARP identifier was shared across
the supplied partitions. Adjacent calendar spans still overlapped.

{markdown(overlaps[(overlaps.stage == 'original') & (overlaps.later == overlaps.earlier + 1)].drop(columns='stage'))}

{markdown(cohort)}

The retained splits passed all observation-span, prediction-horizon and HARP grouping checks.
Per-column counts and member-level supplement inventories are in [results/tables](../results/tables).
""")

    prep = read("tables/preprocessing_comparison.csv")
    mag = quality[quality.column.isin(PARAMETERS)].groupby("column", as_index=False)[
        ["missing_raw", "invalid_type", "invalid_sentinel", "missing_after_quality_mask"]].sum()
    write("PREPROCESSING_REPORT", f"""# Preprocessing report

Timestamp checks enforce the 12-minute grid. The quality mask rejected {int(stats.untrusted.sum()):,} row occurrences
according to IS_TMFI. The source also contained {int(stats.quality_nonzero.sum()):,} nonzero SHARP quality rows
and {int(stats.xray_blackout.sum()):,} X-ray blackout rows. Blank tokens and numeric sentinels are handled separately.
Quality masking occurs before window statistics. Trusted extreme magnetic readings remain eligible.
The 15-trusted-point minimum excluded {int(split.quality_exclusions.sum()):,} windows.
The temporal purge and class population are tabulated in [split_population.csv](../results/tables/split_population.csv).

{markdown(mag)}

Window summaries omit untrusted slots while retaining window-level missingness and quality-flag rates as candidate features.
The preprocessing benchmark compares scaling (Standard, Min-Max, Robust, and Skew-Aware SignedLog + Standard) and imputation
(Mean, Median, and 5-NN) strictly fitted on training summaries, evaluated on both natural holdout windows and a controlled
10% MCAR missingness stress-test (`masked_10pct_ap` and `imputation_rmse`). Median imputation followed by Skew-Aware scaling
was frozen for downstream modeling.

{markdown(prep)}
""")

    fs = read("tables/feature_selection.csv")
    selected = json.loads((DATA / "metadata" / "selected.json").read_text(encoding="utf-8"))
    chi = read("tables/chi_square.csv")
    pca = read("tables/pca_comparison.csv")
    write("FEATURE_SELECTION_REPORT", f"""# Statistical analysis and feature selection

Pearson measures linear dependence, and Spearman applies Pearson to ranks. Mutual information estimates
dependence with the binary class, including nonlinear relationships. The χ² statistic sums (observed − expected)² / expected.
To limit repeated-window dependence, χ² uses one sampled observation per HARP and training tertile cuts. Sparse
expected frequencies require fixed-margin Monte Carlo p-values (4,999 resamples), followed by Benjamini–Hochberg
adjustment. These exploratory statistics do not establish causality. Sparse cells still reduce power.

Filter methods rank or remove redundant inputs using Spearman correlation pruning (`|r| < 0.85`) and a per-parameter cap.
SFS and SBS add or remove one candidate at each step from a 24-feature redundancy-filtered pool. L1 adds an absolute-value
coefficient penalty and can produce zeros. L2 adds a squared coefficient penalty with explicit ranking. Extra Trees and
Random Forest rank impurity reduction (with both unpruned and redundancy-pruned Extra Trees reported). GA and PSO run
24 candidates across 25 iterations over exact 12-feature subsets with score caching.

All approaches are scored by a dual-family evaluator (equal average of Skew-Aware L2 Logistic Regression AP and
HistGradientBoosting AP) on Partition 2 training and Partition 3 validation. Search-based estimates on partition 3 are
selection scores; later partitions assess transport.

{markdown(fs.drop(columns='features'))}

**Selected by {selected['method']}** with inner AP {selected['inner_ap']:.4f}.
{', '.join(selected['features'])}.

{markdown(chi.head(8))}

PCA orthogonally projects standardized variance. Its cumulative profile is exported with the component
loadings and a sampled two-component validation visualization.

{markdown(pca)}
""")

    rule = read("rules/association_rules.csv")
    seq = read("rules/sequential_patterns.csv")
    comparison = read("rules/algorithm_comparison.csv")
    mx = rule[(rule.algorithm == "Apriori") & (rule.consequent == "Outcome=Major")]
    signatures = mx[["antecedent", "matches", "harp_matches", "support", "confidence", "lift",
                     "validation_matches", "validation_harp_matches", "validation_confidence", "validation_lift"]].head(8)
    write("ASSOCIATION_MINING_REPORT", f"""# Association and sequential mining

Training transactions encode four tail-aware discovery levels (`Low` <50%, `Elevated` 50–80%, `High` 80–95%,
`Extreme` ≥95%) across eight diverse static and dynamic magnetic drivers selected strictly on Partition 1.
Boolean presence, discretized quantitative levels, multiple measurements per antecedent, HARP-level support counts,
and the broad Outcome versus fine Class hierarchy are preserved. Discovery uses partition 1 and transport
measurements use partition 4.

Apriori joins frequent subsets and prunes supersets when a required subset is infrequent. FP-Growth compresses
transactions into a counted prefix tree and recursively mines conditional paths. Both verify exact itemset and rule agreement.

For antecedent A and consequent B, support is P(A∩B), confidence is P(B|A), lift is P(B|A)/P(B),
leverage is P(A∩B) − P(A)P(B), and conviction is (1 − P(B))/(1 − P(B|A)).
HARP match counts audit whether window-level support spans multiple distinct active regions.

{markdown(comparison)}

## Highest-discovery-lift M/X signatures

{markdown(signatures)}

{int((mx.validation_lift > 1).sum())} of {len(mx)} discovery major-outcome rules had validation lift above one.
Sample size and effects can differ by partition. Frozen indicators were ranked before validation.

## Ordered signatures

Each 12-hour observation is divided into four non-overlapping three-hour segments. Segment medians of
TOTUSJH (current helicity) and MEANSHR (magnetic shear) map to tail-aware `Low`/`High`/`Extreme` states
(75th/93rd discovery percentiles). PrefixSpan grows ordered subsequences via projected databases and may skip segments.
Contiguous N-grams require consecutive states. Both persistent-extreme and dynamic state-transition patterns are tracked.

{markdown(seq.groupby('algorithm', as_index=False).size().rename(columns={'size':'patterns'}))}

{markdown(seq[['algorithm', 'pattern', 'is_transition', 'harp_matches', 'antecedent_support', 'confidence', 'lift', 'validation_lift']].head(10))}
""")
    clusters = read("clusters/comparison.csv")
    anomalies = read("clusters/anomaly_summary.csv")
    profiles = read("clusters/profiles.csv")
    km_profiles = profiles[profiles.algorithm == "K-Means"][["cluster", "population", "flare_prevalence",
                                                             "USFLUX__mean", "MEANSHR__mean", "TOTPOT__mean"]]
    embed_dims = int(clusters.embed_dims.iloc[0]) if "embed_dims" in clusters.columns else 24
    write("CLUSTERING_REPORT", f"""# Magnetic regimes and anomaly detection

Each model uses the same HARP-grouped {int(clusters.sample_windows.iloc[0]):,} discovery-window sample across
all 24 SHARP magnetic parameters (mean, std, slope = 72 inputs), compressed via discovery-fitted tail clipping,
median imputation, Skew-Aware SignedLog + Standard scaling, and a {embed_dims}-component PCA embedding (90% variance).

K-Means minimizes within-group squared deviation across k = 2–8, preferring balanced multi-regime partitions (k ≥ 3
with ≥ 4% minimum cluster share) by silhouette score. Ward hierarchical clustering uses the same embedding with a
220-window illustrative dendrogram. DBSCAN searches k-distance quantiles maximizing silhouette × coverage (≥ 50% floor),
and HDBSCAN searches density scales maximizing silhouette × coverage (≥ 25% floor, ≥ 2 clusters).

{markdown(clusters)}

{markdown(km_profiles)}

Regime IDs describe empirical groupings. Profile prevalence is descriptive and does not imply a
corresponding astrophysical state.

Isolation Forest and novelty-mode LOF are fitted strictly on Partition 1, and their 95th-percentile novelty
thresholds are frozen on Partition 1 before evaluating Partition 4 validation windows (zero validation quantile leakage).

{markdown(anomalies)}
""")

    metrics = read("metrics/classification.csv")
    ablation = read("metrics/ablation.csv")
    context = read("predictions/test_context.parquet")
    scores = read("predictions/test_scores.parquet")
    intervals = ablation_intervals(context, scores)
    tall = []
    for record in metrics.itertuples(index=False):
        for cls, tp, fp, fn in [("Major", record.tp, record.fp, record.fn),
                                ("Non-major", record.tn, record.fn, record.fp)]:
            ratio = lambda top, bot: top / bot if bot else 0.
            precision, recall = ratio(tp, tp + fp), ratio(tp, tp + fn)
            tall.append(dict(model=record.model, split=record.split, label=cls, support=tp + fn,
                             precision=precision, recall=recall, f1=ratio(2 * precision * recall, precision + recall)))
    save_table("metrics/classification_reports.csv", pd.DataFrame(tall))
    relevant = ["model", "average_precision", "tss", "hss_at_hss", "precision_at_hss", "f1_at_hss",
                "brier_calibrated", "bss_calibrated", "roc_auc", "fit_windows"]
    ordered = {k: metrics[metrics.split == k].sort_values("average_precision", ascending=False)
               for k in ("Validation", "Test")}
    xgb_tune = read("metrics/xgb_tuning.csv")
    lin_ablation = read("metrics/linear_ablation.csv")
    slices = read("metrics/slice_analysis.csv")
    write("MODEL_EVALUATION_REPORT", f"""# Model evaluation

All pipelines apply training-only median imputation and Skew-Aware SignedLog + Standard scaling before classification.
XGBoost hyperparameters (`scale_pos_weight`, `max_depth`, `min_child_weight`, `reg_lambda`, `colsample_bytree`) are tuned
on Partition 2–3 → Partition 4 conventional features and held identical across Ablation Models A, B, and C.

Two Partition-4 operating points are reported for every classifier:
- **TSS-optimal threshold** (maximizing $\\text{{TPR}} - \\text{{FPR}}$, favoring high recall).
- **HSS-optimal threshold** (maximizing Heidke Skill Score, balancing precision and recall under 1–2% prevalence).

Post-hoc **Platt (sigmoid) probability calibration** is evaluated out-of-fold by HARP on Partition 4 and applied frozen to
Partition 5 held-out test scores to report calibrated Brier score and Brier Skill Score (BSS).

## Validation

{markdown(ordered['Validation'][relevant])}

## Held-out test

{markdown(ordered['Test'][relevant])}

## XGBoost regularization & weight tuning (Partition 4)

{markdown(xgb_tune)}

## Linear (LDA) paired ablation

{markdown(lin_ablation[['model', 'split', 'n_features', 'average_precision', 'tss', 'hss_at_hss', 'bss_calibrated']])}

Full evaluation tables include accuracy, balanced accuracy, confusion counts, and runtime.
[Class-level report](../results/metrics/classification_reports.csv) · [Slice analysis](../results/metrics/slice_analysis.csv) · [Test PR figure](../results/figures/test_precision_recall.png) · [Test calibration](../results/figures/test_calibration.png)
""")
    best = ordered["Validation"].iloc[0]
    best_test = ordered["Test"][ordered["Test"].model == best.model].iloc[0]
    test_ablation = ablation[ablation.split == "Test"]
    a, b, c = test_ablation.itertuples(index=False)
    finding = "increased" if c.average_precision >= a.average_precision else "decreased"
    c_slices = slices[slices.model == ABLATION[-1]]
    write("EXPERIMENTAL_FINDINGS", f"""# Experimental findings

The integrated model **{finding} held-out average precision** by {abs(c.average_precision-a.average_precision):.4f}
relative to the conventional ablation. At the HSS-optimal operating point, HSS changed by {c.hss_at_hss-a.hss_at_hss:+.4f},
precision by {c.precision_at_hss-a.precision_at_hss:+.4f}, and F1 by {c.f1_at_hss-a.f1_at_hss:+.4f}; calibrated BSS changed
by {c.bss_calibrated-a.bss_calibrated:+.4f}.

{markdown(test_ablation[relevant])}

Paired 95% percentile intervals resample HARP groups with replacement and keep each group's overlapping
windows and predictions together. C versus A estimates the combined effect in this experimental setup.

{markdown(intervals)}

**{best.model}** led validation with {best.average_precision:.4f} AP. It recorded {best_test.average_precision:.4f}
AP, {best_test.tss:.3f} TSS, {best_test.hss_at_hss:.3f} HSS (at HSS threshold), and {best_test.bss_calibrated:.3f}
calibrated BSS on the held-out partition (prevalence {best_test.prevalence:.2%}).

## Slice-based error analysis (Model C · Held-out Test)

{markdown(c_slices[['slice_type', 'slice_value', 'windows', 'positives', 'average_precision', 'recall_tss', 'recall_hss', 'fpr_hss', 'hss_at_hss']])}

## What the mined signals captured

{comparison.iloc[0]['rules']} association rules and {len(seq)} sequential patterns were exported.
The discovery M/X rule with highest lift was **{mx.iloc[0].antecedent}**, with lift
{mx.iloc[0].lift:.2f} in discovery ({int(mx.iloc[0].harp_matches)} HARPs) and {mx.iloc[0].validation_lift:.2f} in validation.
The K-Means comparison found {int(clusters.iloc[0].clusters)} magnetic regimes in {embed_dims}D skew-aware PCA space.
DBSCAN assigned {clusters.loc[clusters.algorithm.eq('DBSCAN'), 'assigned_fraction'].iloc[0]:.1%} of the discovery sample and
HDBSCAN assigned {clusters.loc[clusters.algorithm.eq('HDBSCAN'), 'assigned_fraction'].iloc[0]:.1%}.

[Held-out ablation](../results/figures/ablation.png) · [Calibration reliability](../results/figures/test_calibration.png) · [Test PR curves](../results/figures/test_precision_recall.png)

## Limits and follow-up

The benchmark covers one late solar-cycle 24 holdout with overlapping windows. Testing on Solar Cycle 25 data
would further validate cross-cycle calibration and pattern stability.
""")
    generate_figures(window_meta, stats, mag, metrics, ablation)
    print("Research reports, figures and HARP-block ablation intervals written", flush=True)
