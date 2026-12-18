# HELIOS project status

## Technical audit and interface revision

- Independently reconciled raw and retained counts, checked the seven source hashes, and verified 431 distinct catalog-linked major flares across 6,234 major-labeled windows.
- Verified ten retained chronological boundaries and found no shared HARPs or archive event IDs. Reproduced metrics and thresholds for all 14 predictive configurations using frozen inference.
- Independently matched 436 rules and 75 sequential patterns against discovery and validation records. Verified cluster coverage and novelty scores. Six 80%-HARP discovery subsamples produced a median adjusted Rand index of 0.961 for K-Means.
- Preserved all existing predictor hashes. The verified pre-revision ZIP contains important code, reports, configuration, brand assets and model artifacts.
- Added four audit reports and a 53-entry syllabus matrix. The imputation comparison remains limited by zero missing selected validation summaries. Calibration and prospective validation are outside the retained study.
- Redesigned all nine pages with a shared chart theme, responsive navigation, a transparent logo, an animated solar hero and archive-backed research cards. Replay uses browser-side controls and server-gated outcomes.
- The revised automated suite passed all 23 tests, including forecast-time plot bounds, outcome isolation, stored predictor integrity and metadata invariance.
- Verified a clean server restart, all nine live routes, a revealed M1.0 false-negative replay, and desktop/mobile views. Browser captures are in `results/screenshots/`.

## Data and protocol

- Verified all seven SWAN-SF archives against Dataverse MD5 and gzip CRC. Moved the unchanged archives to `data/raw/` and the official logo to `assets/`.
- Streamed 331,185 labeled windows across 3,205 HARPs. Matched each FL/NF directory label against its archived flare class. The 6,234 M/X windows represent 1.88% of the original benchmark.
- Windows use 60 observations over 12 hours and a 24-hour forecast. Adjacent original partitions overlapped in time. Full-horizon purging removed 3,181 earlier windows and all retained split checks passed.
- The machine exposes 20 logical CPUs, 16 GB RAM and an RTX 4060 Laptop GPU. The measured full run used four CPU threads with seed 42.

## Experiments and artifacts

- Completed supervised feature experiments including SFS, SBS, L1/L2, trees, GA and PSO. Extra Trees selected 12 conventional inputs. Retained full correlation, chi-square, mutual information and PCA results.
- Apriori and FP-Growth agreed on 983 frequent itemsets and 436 distinct rules. Exported 26 major-outcome rules and 75 PrefixSpan and contiguous N-gram patterns across methods.
- Compared K-Means, Ward linkage, DBSCAN and HDBSCAN. The initial HDBSCAN setting labeled every point as noise. The final bounded search found four groups at 42% assignment coverage. Isolation Forest and novelty LOF were scored on later validation windows.
- Trained 14 classifiers or configurations. LDA led validation with 0.556 AP and scored 0.525 on the held-out test. Test AP was 0.366 for Model A, 0.369 for Model B and 0.378 for Model C. Integrated precision and F1 were lower at the validation-chosen thresholds. The HARP-block interval for C minus A includes zero.
- Exported exact XGBoost TreeSHAP for 519 held-out windows, with 500 representative observations for global interpretation. Replay includes true positives, true negatives, false positives and false negatives, with verified catalog peaks where available.
- Produced 12 project reports and 15 figures, each in PNG and SVG. Completed and visually inspected the nine-page Streamlit application.

## Debugging and reproducibility

- Corrected a transcription of the partition 4 checksum against the published archive manifest. Verified partition checkpoints let the audit resume without repeating processed archives.
- Switched replay linkage from the raw GOES observations to the integrated GOES catalog, which supplies the archived event identifiers.
- Sparse chi-square tables use fixed-margin Monte Carlo p-values. Apriori was corrected to join candidates across every prefix, with exact support agreement checked against FP-Growth.
- Corrected the Windows memory probe to distinguish installed and available RAM. The final full run uses the intended 6,500-window clustering budget and 16,000-window KNN/SVM budget.
- Fixed a rewind in the ingestion fallback that handles malformed numeric cells. All 17 tests passed, including navigation across the nine pages, malformed-input handling, frozen prediction consistency, replay, and TreeSHAP additivity. Checked the live Streamlit interface on local loopback.
- Raw audit and pipeline logs are in `logs/`. Generated artifact versions and hardware are recorded in `data/metadata/environment.json`.

## Study limits

Windows within the same partition can share observations and outcomes. The evaluation is for one historical solar-cycle holdout. Model scores are uncalibrated. The stress-tested HDBSCAN fit is descriptive and the integrated predictor uses K-Means assignment.
