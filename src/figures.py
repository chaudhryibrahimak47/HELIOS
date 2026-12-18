"""Reproducible publication exports from benchmark artifacts."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram

from .common import DATA, RESULTS
from .features import DISPLAY_PARAMETERS
from .prediction import ABLATION
from .protocol import SEED

COLORS = ["#b3561f", "#236b83", "#3c8b76", "#79529a", "#c9901e", "#526278"]
FIGURES = RESULTS / "figures"


def csv(path):
    return pd.read_csv(RESULTS / path)


def parquet(path, **kwargs):
    return pd.read_parquet(RESULTS / path, **kwargs)


def finish(fig, name):
    for extension in ("png", "svg"):
        fig.savefig(FIGURES / f"{name}.{extension}", dpi=260, bbox_inches="tight")
    plt.close(fig)


def generate_figures(meta, stats, mag, metrics, ablation):
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
                         "axes.labelcolor": "#20334a", "text.color": "#1b293c", "axes.grid": True,
                         "grid.alpha": .23, "font.size": 10, "figure.facecolor": "#ffffff"})
    month = meta.groupby(meta.issue.dt.to_period("M")).target.agg(["size", "sum"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 3.8), layout="constrained")
    timestamps = month.index.to_timestamp()
    ax1.fill_between(timestamps, month["sum"] / month["size"], color=COLORS[1], alpha=.8)
    ax1.yaxis.set_major_formatter(PercentFormatter(1))
    ax1.set(title="Major-flare windows over time", ylabel="M/X share", xlabel="Issue month (UTC)")
    for year in ax1.get_xticklabels()[::2]:
        year.set_visible(False)
    classes = meta.flare_class.value_counts().reindex(["FQ", "B", "C", "M", "X"]).dropna()
    ax2.bar(classes.index, classes, color=COLORS[:len(classes)])
    ax2.set_yscale("log")
    ax2.set(title="Benchmark labels", ylabel="Labeled windows (log scale)", xlabel="Strongest flare class")
    finish(fig, "benchmark_activity")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4), layout="constrained")
    ax1.bar(stats.partition, stats.major_rate, color=COLORS[1])
    ax1.yaxis.set_major_formatter(PercentFormatter(1))
    ax1.set(title="Class imbalance by partition", xlabel="SWAN-SF partition", ylabel="M/X window prevalence",
            xticks=stats.partition)
    i = np.arange(len(mag))
    ax2.barh(i - .18, mag.missing_raw, .35, label="Source missing", color=COLORS[1])
    ax2.barh(i + .18, mag.missing_after_quality_mask, .35, label="After trust mask", color=COLORS[0])
    ax2.set(yticks=i, yticklabels=mag.column, title="Magnetic missing values", xlabel="Measurement cells")
    ax2.legend(frameon=False)
    finish(fig, "quality_and_imbalance")

    names = [f"{name}__mean" for name in DISPLAY_PARAMETERS]
    frame = pd.read_parquet(DATA / "processed" / "windows_4.parquet", columns=["target", *names])
    sample = frame.sample(min(6500, len(frame)), random_state=SEED)
    pearson_all = csv("tables/pearson.csv").set_index("Unnamed: 0")
    names = [n for n in names if n in pearson_all.index]
    pearson = pearson_all.loc[names, names]
    fig, axs = plt.subplots(2, 2, figsize=(10.4, 8), layout="constrained")
    heat = axs[0, 0].imshow(pearson, vmin=-1, vmax=1, cmap="RdBu_r")
    axs[0, 0].grid(False)
    axes = [n.split("__")[0] for n in names]
    axs[0, 0].set(xticks=range(len(axes)), yticks=range(len(axes)), yticklabels=axes, title="Training Pearson correlation")
    axs[0, 0].set_xticklabels(axes, rotation=45, ha="right")
    fig.colorbar(heat, ax=axs[0, 0], shrink=.73)
    for value, name in [(0, "Non-major"), (1, "M/X")]:
        values = sample[sample.target == value]
        flux = np.log10(values.USFLUX__mean.where(values.USFLUX__mean > 0)).dropna()
        axs[0, 1].hist(flux, bins=26, density=True, alpha=.55, label=name, color=COLORS[value])
        axs[1, 1].scatter(values.MEANSHR__mean, values.R_VALUE__mean, s=9, alpha=.38, label=name, color=COLORS[value])
    axs[0, 1].set(title="Unsigned flux by outcome", xlabel="log₁₀ mean unsigned flux", ylabel="Density")
    axs[0, 1].legend(frameon=False)
    axs[1, 0].boxplot([sample.loc[sample.target == v, "MEANSHR__mean"].dropna() for v in (0, 1)],
                      tick_labels=["Non-major", "M/X"], showfliers=False)
    axs[1, 0].set(title="Magnetic shear by outcome", ylabel="Mean shear (degrees)")
    axs[1, 1].set(title="Shear and inversion-line flux", xlabel="Mean shear (degrees)", ylabel="Mean R_VALUE")
    axs[1, 1].legend(frameon=False)
    finish(fig, "magnetic_eda")

    pca = csv("tables/pca_variance.csv")
    fig, ax = plt.subplots(figsize=(7.2, 3.6), layout="constrained")
    ax.bar(pca.component, pca.variance, color=COLORS[1], label="Individual")
    ax.plot(pca.component, pca.cumulative, color=COLORS[0], marker=".", label="Cumulative")
    ax.set(title="Variance explained by magnetic principal components", xlabel="Component", ylabel="Explained variance")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(frameon=False)
    finish(fig, "pca_variance")

    projections = parquet("clusters/projections.parquet")
    fig, axs = plt.subplots(2, 2, figsize=(10, 7.8), layout="constrained")
    for ax, (algorithm, group) in zip(axs.ravel(), projections.groupby("algorithm", sort=False)):
        for cluster, part in group.groupby("cluster"):
            ax.scatter(part.PC1, part.PC2, color="#bfccd4" if cluster == -1 else COLORS[cluster % len(COLORS)],
                       label="Noise" if cluster == -1 else str(cluster), s=8, alpha=.55)
        ax.set(title=algorithm, xlabel="PC1", ylabel="PC2")
        ax.legend(frameon=False, markerscale=1.8, ncols=3)
    finish(fig, "magnetic_regimes")

    fig, (a, b) = plt.subplots(1, 2, figsize=(10.2, 4), layout="constrained")
    elbow = csv("clusters/kmeans_elbow.csv")
    a.plot(elbow.k, elbow.inertia, "o-", color=COLORS[1])
    a.set(title="K-Means elbow", xlabel="Number of clusters", ylabel="Within-cluster sum of squares")
    dendrogram(csv("clusters/dendrogram.csv").to_numpy(), ax=b, truncate_mode="lastp", p=25,
               no_labels=True, above_threshold_color=COLORS[1])
    b.set(title="Ward dendrogram (representative sample)", ylabel="Merge distance")
    finish(fig, "cluster_structure")

    rules = csv("rules/association_rules.csv")
    rules = rules[(rules.algorithm == "Apriori") & (rules.consequent == "Outcome=Major")]
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    sc = ax.scatter(rules.support, rules.confidence, c=rules.validation_lift, cmap="viridis",
                    s=30 + 20 * rules.lift, edgecolor="white", linewidth=.5)
    ax.set(title="M/X association-rule quality", xlabel="Discovery support", ylabel="Discovery confidence")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    fig.colorbar(sc, ax=ax, label="Validation lift")
    finish(fig, "association_rules")

    curves = parquet("metrics/curves.parquet")
    best = metrics[metrics.split.eq("Validation")].sort_values("average_precision", ascending=False).iloc[0].model
    held_metrics = metrics[metrics.split.eq("Test")].set_index("model")
    for name, basename, xlabel, ylabel in [
        ("PR", "test_precision_recall", "Recall", "Precision"),
        ("ROC", "test_roc", "False positive rate", "True positive rate"),
    ]:
        fig, ax = plt.subplots(figsize=(7.4, 4.8), layout="constrained")
        for color, model in zip(COLORS, list(dict.fromkeys([best, *ABLATION]))):
            data = curves[(curves.split == "Test") & (curves.curve == name) & (curves.model == model)]
            metric = "average_precision" if name == "PR" else "roc_auc"
            ax.plot(data.x, data.y, lw=1.8, label=f"{model} ({held_metrics.loc[model, metric]:.3f})", color=color)
        if name == "PR":
            ax.axhline(held_metrics.prevalence.iloc[0], color="#8997a5", ls="--", label="Test prevalence")
        else:
            ax.plot([0, 1], [0, 1], "--", color="#8997a5", label="Diagonal baseline")
        ax.set(title=f"Held-out {name} comparison", xlabel=xlabel, ylabel=ylabel, xlim=(0, 1), ylim=(0, 1.01))
        ax.legend(frameon=False, fontsize=8)
        finish(fig, basename)

    # Calibration reliability diagram on held-out Test partition
    cal_curves = curves[(curves.split == "Test") & (curves.curve == "Calibration")]
    if not cal_curves.empty:
        fig, ax = plt.subplots(figsize=(6.8, 4.6), layout="constrained")
        for color, model in zip(COLORS, list(dict.fromkeys([best, *ABLATION]))):
            data = cal_curves[cal_curves.model == model]
            if not data.empty:
                bss = held_metrics.loc[model, "bss_calibrated"] if "bss_calibrated" in held_metrics.columns else np.nan
                label = f"{model} (BSS {bss:.3f})" if np.isfinite(bss) else model
                ax.plot(data.x, data.y, "o-", lw=1.7, ms=4, label=label, color=color)
        ax.plot([0, 1], [0, 1], "--", color="#8997a5", label="Perfect calibration")
        ax.set(title="Held-out Platt-calibrated reliability", xlabel="Mean predicted probability",
               ylabel="Observed M/X frequency", xlim=(0, 1), ylim=(0, 1))
        ax.legend(frameon=False, fontsize=8)
        finish(fig, "test_calibration")
    fig, ax = plt.subplots(figsize=(8.4, 4.1), layout="constrained")
    panels = ablation.pivot(index="model", columns="split", values="average_precision").loc[list(ABLATION)]
    panels[["Validation", "Test"]].plot.barh(ax=ax, color=[COLORS[1], COLORS[0]])
    ax.set(title="Average precision across ablation variants", xlabel="Average precision", ylabel="")
    ax.invert_yaxis()
    ax.legend(frameon=False)
    finish(fig, "ablation")

    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.6), layout="constrained")
    for ax, model in zip(axs, ABLATION):
        r = held_metrics.loc[model]
        matrix = [[int(r.tn), int(r.fp)], [int(r.fn), int(r.tp)]]
        ax.imshow(np.log1p(matrix), cmap="Blues")
        ax.grid(False)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{matrix[i][j]:,}", ha="center", va="center",
                        color="white" if matrix[i][j] >= max(map(max, matrix)) * .5 else "#20334a")
        ax.set(title=model.split(" · ")[0], xlabel="Predicted", ylabel="Recorded",
               xticks=[0, 1], yticks=[0, 1], xticklabels=["Non-MX", "M/X"], yticklabels=["Non-MX", "M/X"])
    finish(fig, "test_confusion_matrices")

    test_ctx = parquet("predictions/test_context.parquet", columns=["window_id", "harp", "target"])
    test_sc = parquet("predictions/test_scores.parquet", filters=[("model", "==", ABLATION[-1])])
    tp_cases = test_ctx.merge(test_sc, on="window_id")
    tp_cases = tp_cases[tp_cases.target.eq(1) & tp_cases.predicted].sort_values("score", ascending=False)
    if not tp_cases.empty:
        case = tp_cases.iloc[0]
        trace = pd.read_parquet(DATA / "processed" / "traces_5.parquet", filters=[("window_id", "==", int(case.window_id))])
        fig, axs = plt.subplots(2, 1, figsize=(9, 4.9), sharex=True, layout="constrained")
        for index, (ax, name) in enumerate(zip(axs, ["USFLUX", "MEANSHR"])):
            ax.plot(trace.timestamp, trace[name], ".-", color=COLORS[index])
            ax.set(ylabel=name)
        axs[0].set(title=f"Observed magnetic history for HARP {int(case.harp)}")
        axs[1].set(xlabel="Measurement time (UTC)")
        finish(fig, "historical_magnetic_window")
