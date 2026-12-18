"""Run or resume HELIOS's offline experimental pipeline."""

import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common import DATA, ROOT, config, hardware, save_json

PHASES = {
    "audit": ("ingestion", "features"),
    "split": ("protocol",),
    "selection": ("selection", "transforms"),
    "patterns": ("patterns",),
    "regimes": ("regimes", "transforms"),
    "train": ("prediction", "transforms"),
    "report": ("reporting", "figures"),
}
DEPENDENCIES = {
    "audit": [], "split": ["audit"], "selection": ["split"], "patterns": ["split"],
    "regimes": ["split"], "train": ["selection", "patterns", "regimes"],
    "report": ["audit", "split", "selection", "patterns", "regimes", "train"],
}
OUTPUTS = {
    "audit": ["results/tables/dataset_inventory.csv", "results/tables/partition_statistics.csv",
              "results/tables/column_quality.csv", "results/tables/SWAN_members.csv",
              "results/tables/addenda_members.csv", "data/metadata/events.parquet"] + [
                  f"data/processed/{kind}_{n}.parquet" for kind in ("windows", "traces") for n in range(1, 6)],
    "split": ["data/metadata/split.parquet", "results/tables/temporal_overlap.csv", "results/tables/split_population.csv"],
    "selection": ["data/metadata/selected.json", *[f"results/tables/{name}.csv" for name in (
        "feature_selection", "pearson", "spearman", "chi_square", "mutual_information",
        "preprocessing_comparison", "pca_variance", "pca_loadings", "pca_comparison", "feature_consensus",
    )], "results/tables/pca_projection.parquet"],
    "patterns": ["models/patterns.joblib", *[f"results/rules/{name}.csv" for name in (
        "association_rules", "sequential_patterns", "frequent_itemsets", "model_patterns",
        "algorithm_comparison", "discretization",
    )]],
    "regimes": ["models/regimes.joblib", "results/clusters/projections.parquet",
                "results/clusters/validation_anomalies.parquet", *[f"results/clusters/{name}.csv" for name in (
                    "comparison", "profiles", "kmeans_elbow", "dendrogram", "dbscan_search",
                    "hdbscan_search", "dbscan_point_types", "anomaly_summary",
                )]],
    "train": ["models/registry.json", "results/predictions/test_context.parquet", "results/predictions/test_scores.parquet",
              "results/metrics/classification.csv", "results/metrics/ablation.csv", "results/metrics/curves.parquet",
              "results/metrics/xgb_tuning.csv", "results/metrics/linear_ablation.csv",
              "results/metrics/slice_analysis.csv"] + [
                  f"models/classifier_{i:02}.joblib" for i in range(14)],
    "report": ["reports/DATASET_AUDIT.md", "reports/EXPERIMENTAL_FINDINGS.md", "results/figures/test_precision_recall.png",
               "results/tables/data_dictionary.csv", "results/tables/feature_dictionary.csv",
               "results/metrics/ablation_harp_intervals.csv", "results/metrics/classification_reports.csv"],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["fast", "full"], default="full")
    parser.add_argument("--phase", choices=PHASES, action="append", help="Run named phase and needed dependencies")
    parser.add_argument("--force", action="store_true", help="Rerun explicitly selected phases, or all phases")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    settings, resources = config("model"), hardware()
    budget = dict(settings[args.mode])
    ram = resources["memory_bytes"]
    if ram and ram < 8 * 1024 ** 3:
        budget["cluster_sample"] = min(budget["cluster_sample"], 2500)
        budget["expensive_sample"] = min(budget["expensive_sample"], 6500)
    budget["threads"] = min(settings["max_threads"], resources["logical_cpus"] or 1)
    os.environ["OMP_NUM_THREADS"] = str(budget["threads"])
    os.environ["OPENBLAS_NUM_THREADS"] = str(budget["threads"])
    os.environ["MKL_NUM_THREADS"] = str(budget["threads"])

    from threadpoolctl import threadpool_limits
    from src.ingestion import audit_dataset
    from src.protocol import prepare_splits
    from src.selection import run_selection
    from src.patterns import run_patterns
    from src.regimes import run_regimes
    from src.prediction import run_prediction

    def report():
        from src.reporting import build_reports
        build_reports()

    dependencies = ["numpy", "pandas", "pyarrow", "scipy", "scikit-learn", "xgboost",
                    "joblib", "streamlit", "plotly", "matplotlib", "threadpoolctl"]
    environment = {"python": sys.version.split()[0], "versions": {n: version(n) for n in dependencies},
                   "hardware": resources, "mode": args.mode, "budget": budget, "seed": settings["seed"]}
    save_json(DATA / "metadata" / "environment.json", environment)
    actions = {"audit": lambda: audit_dataset(args.force and (not args.phase or "audit" in args.phase)),
               "split": prepare_splits, "selection": lambda: run_selection(budget), "patterns": run_patterns,
               "regimes": lambda: run_regimes(budget), "train": lambda: run_prediction(budget),
               "report": report}
    done = {}

    def execute(phase):
        if phase in done:
            return
        for dependency in DEPENDENCIES[phase]:
            execute(dependency)
        h = hashlib.sha256()
        for module in PHASES[phase]:
            h.update((ROOT / "src" / f"{module}.py").read_bytes())
        for name in ("dataset", "model"):
            if name == "dataset" or phase not in {"audit", "split"}:
                h.update((ROOT / "config" / f"{name}.toml").read_bytes())
        if phase == "audit":
            h.update(str([(p.name, p.stat().st_size, p.stat().st_mtime_ns)
                          for p in sorted((DATA / "raw").iterdir()) if p.is_file()]).encode())
        if phase not in {"audit", "split", "patterns"}:
            h.update(json.dumps({k: v for k, v in environment.items() if k != "hardware"},
                                sort_keys=True).encode())
        h.update(repr([done[p] for p in DEPENDENCIES[phase]]).encode())
        marker = DATA / "metadata" / f"phase_{phase}.json"
        cached = json.loads(marker.read_text(encoding="utf-8")) if marker.exists() else {}
        forced = args.force and (not args.phase or phase in args.phase)
        if not forced and cached.get("signature") == h.hexdigest() and all(
                (ROOT / path).is_file() for path in OUTPUTS[phase]):
            print(f"[{phase}] checkpoint", flush=True)
            done[phase] = cached["generation"]
            return
        start = perf_counter()
        print(f"[{phase}] running", flush=True)
        actions[phase]()
        generation = os.urandom(8).hex()
        save_json(marker, {"signature": h.hexdigest(), "generation": generation,
                           "seconds": perf_counter() - start})
        done[phase] = generation
        print(f"[{phase}] complete in {perf_counter() - start:.1f}s", flush=True)

    with threadpool_limits(limits=budget["threads"]):
        for phase in args.phase or PHASES:
            execute(phase)


if __name__ == "__main__":
    main()
