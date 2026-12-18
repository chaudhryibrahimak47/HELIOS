# HELIOS — Solar Intelligence System

**An Integrated Data Mining Framework for Solar Magnetic Pattern Discovery, Anomaly Detection and Major Solar Flare Prediction**

HELIOS is a historical research prototype for a fifth-semester Data Mining project. It studies whether mined magnetic signatures and unsupervised diagnostics improve forecasts of M/X-class flares in the supplied SWAN-SF benchmark.

![Official HELIOS logo](assets/Helios.png)

## Run on Windows

Run these commands from the project directory with Python 3.13.

```powershell
python -m pip install -r requirements.txt
python scripts/run_pipeline.py
python scripts/verify_project.py --hash-archives
python scripts/write_final_audit.py
python -m unittest discover -s tests -v
streamlit run app.py
```

Open [HELIOS locally](http://localhost:8501). An existing run with valid artifacts can launch directly with the last command.

## Reproduce the experiments

The seven original gzip archives belong in `data/raw/`. Keep the original names or the corresponding extensionless names. Archive conversion is streamed and validated against the published checksums. Current results use the full profile and seed 42.

| Action | Command |
| --- | --- |
| Inspect and convert local archives | `python scripts/audit_dataset.py` |
| Apply the chronological split | `python scripts/run_pipeline.py --phase split` |
| Run feature selection | `python scripts/run_pipeline.py --phase selection` |
| Mine association and sequential patterns | `python scripts/run_pipeline.py --phase patterns` |
| Compare regimes and novelty scores | `python scripts/run_pipeline.py --phase regimes` |
| Train classifiers and ablations | `python scripts/run_pipeline.py --phase train` |
| Generate exact TreeSHAP and replay cases | `python scripts/run_pipeline.py --phase explain` |
| Generate reports and figures | `python scripts/run_pipeline.py --phase report` |
| Complete a reduced-budget development run | `python scripts/run_pipeline.py --mode fast` |

The master runner resumes valid checkpoints and runs dependencies for a named phase. Use `--force --phase <name>` to regenerate an individual phase. Use `--force` alone to revalidate and rebuild through the original archives. Fast mode uses the same complete audit and split with smaller computational budgets and replaces the current analytical outputs.

- Source files are in `src/` and the nine application views are in `views/`.
- The pipeline saves Parquet observations in `data/processed/`, checks and manifests in `data/metadata/`, and frozen pipelines in `models/`.
- `results/` contains exported tables, predictions, rules, cluster profiles, TreeSHAP values and figures.
- Edit `contributors` in [config/app.toml](config/app.toml) to supply group details.

## Reports

- [Final technical audit](reports/FINAL_TECHNICAL_AUDIT.md), [syllabus compliance](reports/SYLLABUS_COMPLIANCE.md), [leakage validation](reports/LEAKAGE_VALIDATION.md), and [experiment verification](reports/EXPERIMENT_VERIFICATION.md)
- [Dataset audit](reports/DATASET_AUDIT.md) and [data dictionary](reports/DATA_DICTIONARY.md)
- [Methodology](reports/METHODOLOGY.md), [preprocessing](reports/PREPROCESSING_REPORT.md), and [feature engineering](reports/FEATURE_ENGINEERING.md)
- [Feature selection](reports/FEATURE_SELECTION_REPORT.md), [pattern mining](reports/ASSOCIATION_MINING_REPORT.md), and [clustering](reports/CLUSTERING_REPORT.md)
- [Model evaluation](reports/MODEL_EVALUATION_REPORT.md) and [experimental findings](reports/EXPERIMENTAL_FINDINGS.md)
- [User guide](reports/USER_GUIDE.md), [references](reports/REFERENCES.md), and [project status](PROJECT_STATUS.md)

The audit commands verify the saved study through independent archive, leakage, and artifact checks. They never refit predictors. Omit `--hash-archives` to skip rereading compressed source bytes. Run `python scripts/build_brand_assets.py` to regenerate the compact display derivatives of the original `assets/Helios.png` and the procedural solar illustration.
