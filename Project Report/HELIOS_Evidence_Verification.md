# HELIOS | Evidence and viva notes

Prepared 18 December 2026. Keep this file with the project for discussion. Submit the report separately. Paths are relative to the HELIOS workspace. The final presentation and its speaker notes establish the narrative. The numerical evidence comes from the data, fitted models and current result tables.

## What the forecast means

A row is a 12-hour history of one tracked HMI active region patch (HARP). The target is any M- or X-class flare in the following 24 hours. Windows can share measurements and outcomes. Counts of correct alerts are window counts. The archive cannot tell us how many distinct events a future operational warning service would catch.

### Archive integrity and population

Read `config/dataset.toml`, `src/ingestion.py`, `data/metadata/final_verification.json`, `data/metadata/partition1.json` through `partition5.json`, and `results/tables/verified_partitions.csv`. The optional hash rerun flag in final_verification.json is false. Ingestion records the original gzip CRC and MD5 checks. We separately read all seven compressed archives for this report and matched their byte counts and MD5 values against `results/tables/verified_archives.csv` and the ingestion constants. The files in `data/raw` are unchanged.

| File | Bytes | Computed MD5 |
|---|---:|---|
| partition1_instances.tar.gz | 1,273,859,189 | b54602205c0a0d997501043ad8364e4f |
| partition2_instances.tar.gz | 1,512,325,420 | 6122eaa088c2ae75551c6f12efa3d081 |
| partition3_instances.tar.gz | 736,247,805 | 4b291532dc5d17b327807957c314f03f |
| partition4_instances.tar.gz | 885,390,803 | f0cee52b3e5346eaaa5a2fc6bc05bd64 |
| partition5_instances.tar.gz | 1,301,114,492 | 425e58374798e4c34cc99375c0d2bc27 |
| SWAN.tar.gz | 735,206,766 | 379da8ba2920a82c81d1c4d3293fc709 |
| addenda.tar.gz | 34,042,374 | 82c4ab7d6593cb34dfb4d9c216767eae |

- All five raw partitions contain 331,185 windows for 3,205 distinct patches. Multiplying by 60 time slots gives 19,871,100 rows. A time slot may occur in multiple windows. The first observation was 1 May 2010, the last 17 August 2018.
- M and X contributed 5,689 + 545 = 6,234 labels, or 1.882332%. A constant negative decision is correct for 324,951 / 331,185 = 98.117668% and detects no positives. There are 431 distinct verified major events. See `data/metadata/events.parquet` and the dataset section of the verification JSON. Figure 3 groups the original windows by issue month.
- `src/protocol.py`, `data/metadata/protocol.json`, `data/metadata/split.parquet` and `results/tables/verified_boundaries.csv` show the chronological split. Earlier horizons end by the earliest later observation. No HARP or event ID crosses the ten retained partition pairs. This safeguard removes 3,181 windows. The remaining 72,627 + 87,789 + 41,491 + 50,732 + 75,365 = 328,004 contain 1,162 + 1,268 + 1,322 + 1,076 + 990 = 5,818 positives.

## Experimental design and input preparation

`data/metadata/environment.json` and `config/model.toml` identify the full run, seed 42, four threads and Python 3.12.3. Local rescoring used Python 3.13.7. No models were retrained. P1 supplies discovery cutoffs. P2 fits candidate input sets and P3 validates them. P2 + P3 supply 129,280 windows and 2,590 positives for refitting. P4 chooses the model, fits probability calibration and fixes the TSS and HSS cutoffs. P5 stays separate for testing. Grouped sampling can exceed the nominal budget because it keeps entire regions together.

- **Quality.** `results/tables/partition_statistics.csv`, `column_quality.csv`, `src/features.py` and `src/transforms.py` document 917,430 / 19,871,100 = 4.617% untrusted slots. Exclude invalid magnetic values before summarising. The standard prediction workflow imputes medians, compresses skewed columns using a signed log above absolute skew 1.5 and standardises with training parameters.
- **Sensitivity check.** In `results/tables/preprocessing_comparison.csv`, skew-aware median and 5-neighbour preprocessing scored 0.34806 and 0.34805 AP on a 4,165-window validation subset. With a controlled 10% missing-value mask they scored 0.17295 and 0.31911. This stress test is separate from the final test. No replacement data were generated for the report.
- **Feature counts.** `results/tables/feature_dictionary.csv` lists 24 × 13 = 312 summaries. Remove 24 missing fractions, add window missing rate, nonzero quality rate and two heliocentric-angle summaries to obtain 292. Separate three-hour medians support sequences. Figure 5 uses window 5000332 in `data/processed/traces_5.parquet` and `windows_5.parquet`. The mean, minimum and maximum match the stored row. The gap is an excluded reading.
- **Input search.** `src/selection.py`, `results/tables/feature_selection.csv`, `chi_square.csv`, `pca_comparison.csv` and `data/metadata/selected.json`. The grouped P2 budget is 16,000. Final candidate scoring uses P3. The winning sequential forward subset averages (0.43717136 + 0.41536447) / 2 = 0.42626791 across balanced logistic and histogram gradient boosting probes. Particle swarm scores 0.42518. The first 12 PCA components score 0.29926. Full inputs score 0.28547. Eligible subsets have 6–18 features and exclude reference configurations. Reduction is 100 × (292 − 12) / 292 = 95.89%. Chi-square uses one representative per 174 sampled regions, with fixed-margin Monte Carlo for sparse cells and Benjamini–Hochberg adjustment. The minimum adjusted p is 0.3723, so its ranking provides no 5% significance claim.

The 12 chosen inputs from eight parameters are  `R_VALUE__min`,  `MEANGBH__min`,  `MEANGBH__max`,  `EPSY__range`,  `MEANJZD__max_step`,  `EPSZ__max`,  `EPSY__min`,  `R_VALUE__max_step`,  `MEANPOT__max_step`,  `MEANPOT__max`,  `MEANGAM__max_step`,  `MEANGBZ__max`.

## Discovery, validation and interpretation

| Topic | Evidence | Check and interpretation |
|---|---|---|
| Regimes | `src/regimes.py`, `results/clusters/comparison.csv`, `profiles.csv`, `projections.parquet`, `kmeans_elbow.csv`, `kmeans_stability_audit.csv` | 6,527 P1 windows. Clip 72 summaries at 0.5 and 99.5 percentiles, impute, transform, scale and retain 90% variance in 20 PCs. Figure 8 displays only two dimensions for 3,500 points. Four K-Means groups meet the size and group-count constraints. Median adjusted Rand index 0.812 across six region resamples. Group 1 has 93 / 641 = 14.51% compared with 164 / 6,527 = 2.51% among sampled P1 windows. Density scores omit noise. |
| Novelty | `results/clusters/anomaly_summary.csv`, `validation_anomalies.parquet` | Negate score_samples and freeze the discovery 95th percentile. Isolation Forest uses 150 trees and 512 samples. LOF uses 25 neighbours. On P4 each detector partitions 50,732 rows and 1,076 positives. The threshold includes equality. |
| Joint conditions | `src/patterns.py`, `results/rules/algorithm_comparison.csv`, `frequent_itemsets.csv`, `association_rules.csv`, `discretization.csv` | Each miner finds 517 itemsets and 256 rules, including 11 major outcomes. Do not sum duplicate outputs. The rule uses ABSNJZH__range and R_VALUE__max in their top discovery bands. P4 confidence = 645 / 1,650 = 39.09%. Support = 645 / 50,732 = 1.27%. Divide confidence by 1,076 / 50,732 to obtain 18.43 lift. Matches span 31 regions. |
| Order | `results/rules/sequential_patterns.csv`, `model_patterns.csv` | Four three-hour blocks, 0.5% minimum sequential support, P1 extreme cutoff at percentile 93. TOTUSJH and MEANSHR both extreme in two adjacent blocks give 410 / 1,218 = 33.66% on P4, lift 15.87, 16 regions. PrefixSpan permits gaps and matches 1,223 windows for the same symbols. There are 29 saved N-gram and 30 PrefixSpan records. |

## Classification and alert decisions

`src/prediction.py`, `models/registry.json`, `results/metrics/classification.csv` and `verified_classification.csv` identify 14 configurations including a baseline. Unweighted logistic regression with C = 0.25 leads P4 by AP (0.5369005). The separate Platt calibration maps scores to probability estimates. Both cutoffs apply to the raw score.

| P5 decision | True positive | False positive | False negative | True negative | Precision | Recall | F1 | TSS | HSS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TSS choice, score ≥ 0.04520335 | 870 | 4,015 | 120 | 70,360 | 17.81% | 87.88% | 0.2962 | 0.8248 | 0.2805 |
| HSS choice, score ≥ 0.23932181 | 444 | 368 | 546 | 74,007 | 54.68% | 44.85% | 0.4928 | 0.4435 | 0.4867 |

Each row sums to 75,365 and contains 990 positives. Precision = TP / (TP + FP). Recall = TP / (TP + FN). F1 = 2TP / (2TP + FP + FN). TSS subtracts FP / (FP + TN) from recall. HSS adjusts observed agreement for chance. The stricter setting avoids 3,647 false alerts while missing 426 additional positive windows. AP integrates precision across recall increments. Both settings share the same P5 ranking and AP of 0.52683170.

### Fresh inference check

We reloaded the frozen models, ran all P5 windows and matched records by window_id to `results/predictions/test_scores.parquet`. Labels also came from `results/predictions/test_context.parquet` for the independent classification check. Small floating-point differences fall below the dashboard tolerance of 0.000001. The last column checks both cutoffs.

| Model | Windows | Recomputed AP | Scores differing at any digit | Largest absolute difference | Decision mismatches |
|---|---:|---:|---:|---:|---:|
| Logistic · Unweighted | 75,365 | 0.52683170 | 13589 | 8.882e-16 | 0 |
| Model A · Conventional | 75,365 | 0.51122875 | 42 | 7.451e-09 | 0 |
| Model B · Patterns | 75,365 | 0.50231889 | 31 | 7.451e-09 | 0 |
| Model C · Integrated | 75,365 | 0.52527449 | 44 | 5.96e-08 | 0 |

**How Reveal works.** See `app.py`, `views/prediction.py`, `views/shared.py` and `src/prediction.py`. The first reveal runs predict_historical, compares the result with the saved score and displays the decision. The second reveal displays the actual historical outcome. The model stays fixed. For window 5000332 at 05:00 UTC on 8 September 2017, recomputing the logistic score from the intercept and all coefficient products gives 0.44565219. This exceeds both cutoffs. The archive records M8.1. The three largest absolute log-odds terms are +9.4466 for R_VALUE__min, −1.7010 for MEANGBZ__max and −1.1936 for R_VALUE__max_step. These are local model contributions and carry no causal interpretation.

**Ablation.** See `results/metrics/xgb_tuning.csv`, `ablation.csv` and `ablation_harp_intervals.csv`. The tuned XGBoost comparison keeps weight 6.99, depth 3, minimum child weight 25, lambda 15 and column sampling 0.70. Model A has 12 conventional inputs. B adds eight rule indicators and six sequence indicators. C adds four cluster flags, a relative distance margin and two anomaly scores. C minus A test AP = 0.52527449 − 0.51122875 = +0.01404574. The 95% paired interval [−0.02310, +0.05212] uses 250 draws over 758 patches. At the separate HSS cutoffs the change in precision is 100 × (0.35397693 − 0.53930131) = −18.53 percentage points. At the TSS cutoffs it is +0.11 percentage points. The comparison cannot establish a reliable improvement.

## Discrepancies and decisions

- `PROJECT_STATUS.md` describes an earlier nine-page application, earlier TreeSHAP exports, 983 itemsets, 436 rules, 75 sequence records and an LDA leader. Current app navigation, saved prediction rows and registry establish the seven pages and the logistic model used here. Figure 11 includes the reference and ablation configurations. The report uses direct logistic contributions for the example.
- `results/tables/implementation_audit.csv` mentions an Extra Trees winner. The final feature table, saved selection and classifier inputs agree on SFS.
- All 16 binary model files match the archived SHA-256 values. The registry text file matches after normalising Windows CRLF to LF in memory. The file on disk was left untouched.
- The original cover contained older assignment details. Dr Faridoon Khan and 19 December 2026 were confirmed by the group. [Department] remains editable. The institution emblem is the original image. The first body page is numbered 1 after an unnumbered cover.
- Figures 1 and 4 reuse conceptual artwork from `Presentation/work/earth.png` and `kdd.png`. These are illustrations. Figures 14 and 15 are local application captures. Other diagrams and plots were constructed for this report. `Project Report/work/charts.py`, `arithmetic.txt`, `hashcheck.py` and `rescore.py` document checks and sources.
- Microsoft Word reopened the saved report. The PDF contains 15 pages, 13 working contents destinations and 12 reference links matching the Word relationships. The Word source retains six native tables, numbered captions and an automatic contents field. Each page and the contact sheet were reviewed. Original template SHA-256 is bc6d49bbc9ee4945f89f74dc48d9a511119b4e4b417714c48eeb38b47044a1ca.

## References in report order

Sources 1–2 cover radiation and space weather, 3–6 cover the data and sampling, 7 explains precision–recall evaluation, 8–9 cover novelty detectors and 10–12 describe rule and sequence mining. Project scores come from local experiments.

1. NOAA Space Weather Prediction Center, [Solar flares (radio blackouts)](https://www.spaceweather.gov/phenomena/solar-flares-radio-blackouts). Accessed Dec. 18, 2026.
2. NASA, [The Heliopedia](https://science.nasa.gov/reference/the-heliopedia/). Accessed Dec. 18, 2026.
3. R. A. Angryk et al., [SWAN-SF](https://doi.org/10.7910/DVN/EBCFKM). Harvard Dataverse, ver. 1, 2020.
4. R. A. Angryk et al., [Multivariate time series dataset for space weather data analytics](https://doi.org/10.1038/s41597-020-0548-x). Scientific Data, vol. 7, art. 227, 2020.
5. M. G. Bobra et al., [The Helioseismic and Magnetic Imager (HMI) vector magnetic field pipeline: SHARPs – Space-Weather HMI Active Region Patches](https://doi.org/10.1007/s11207-014-0529-3). Solar Physics, vol. 289, pp. 3549–3578, 2014.
6. A. Ahmadzadeh et al., [How to train your flare prediction model: Revisiting robust sampling of rare events](https://doi.org/10.3847/1538-4365/abec88). Astrophys. J. Suppl. Ser., vol. 254, art. 23, 2021.
7. T. Saito and M. Rehmsmeier, [The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets](https://doi.org/10.1371/journal.pone.0118432). PLOS ONE, vol. 10, no. 3, e0118432, 2015.
8. F. T. Liu, K. M. Ting and Z.-H. Zhou, [Isolation Forest](https://doi.org/10.1109/ICDM.2008.17). Proc. IEEE ICDM, pp. 413–422, 2008.
9. M. M. Breunig et al., [LOF: Identifying density-based local outliers](https://doi.org/10.1145/342893.342388). Proc. ACM SIGMOD, pp. 93–104, 2000.
10. R. Agrawal and R. Srikant, [Fast algorithms for mining association rules](https://www.vldb.org/conf/1994/P487.PDF). Proc. VLDB, pp. 487–499, 1994.
11. J. Han, J. Pei and Y. Yin, [Mining frequent patterns without candidate generation](https://doi.org/10.1145/342009.335372). Proc. ACM SIGMOD, pp. 1–12, 2000.
12. J. Pei et al., [PrefixSpan: Mining sequential patterns efficiently by prefix-projected pattern growth](https://doi.org/10.1109/ICDE.2001.914830). Proc. IEEE ICDE, pp. 215–224, 2001.
