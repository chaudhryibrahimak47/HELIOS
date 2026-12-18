# Scientific methodology

Does giving a fixed XGBoost classifier access to frozen magnetic patterns, magnetic regimes and novelty scores improve held-out major-flare prediction beyond engineered magnetic summaries?

The unit is a published SWAN-SF HARP window. At issue time t the observation interval is [t − 12 h, t) and the forecast interval is [t, t + 24 h). With a 12-minute cadence, the last observation lies at t − 12 min. The archive's FL label corresponds to at least one M- or X-class flare, starting at M1.0. NF is the supplied non-major population. The target preserves archive eligibility and FL/NF membership. The filename records the strongest associated flare with FQ for quiet windows and class/magnitude, event ID and verification status where applicable. SWAN-SF uses published association and window-eligibility criteria. A HARP is an SDO/HMI tracked patch and NOAA regions need not map one-to-one with HARPs. [Dataset descriptor](https://doi.org/10.1038/s41597-020-0548-x) · [SWAN-SF benchmark tutorial](https://dmlab.cs.gsu.edu/bigdata/bigdata-tutorial-2020/BigData20_Tutorial_6_slides.pdf#page=79)

## Chronological evaluation

| Partition | Role |
| --- | --- |
| 1 | Frozen target-informed rule and sequence discovery. Unsupervised regime and novelty fitting. |
| 2 | Internal training for feature selection, followed by classifier fitting. |
| 3 | Internal chronological validation of candidate features, followed by classifier fitting. |
| 4 | Pattern transport checks, validation model comparison, imbalance choice and TSS threshold selection. |
| 5 | Held-out evaluation and retrospective replay and explanation after model and threshold choices. |

The local observation dates overlap at adjacent partition boundaries. HELIOS purges earlier windows when their forecast ends after the first later observation, or their HARP occurs in a later original partition. The identical rule applies at discovery and inner-validation boundaries. It checks retained partition pairs for reach across the boundary, shared HARP identifiers and outcome availability. Source outcome labels and the event catalog remain outside the predictor whitelist. Sequence summaries, slopes and all other window transforms use the fixed observation grid only.

Feature-selection imputers, scales, fitted classifiers and PCA use internal training data. Final model preprocessing fits on partitions 2–3. Rule quantiles and rule ranking use partition 1. Partitions 2–5 receive that frozen mapping, so a training window's label cannot select its own target-informed indicators. Clustering and anomaly fits receive magnetic summaries from a seed-fixed discovery sample. HDBSCAN and hierarchical clustering are descriptive. Classifier augmentation uses frozen K-Means assignments, a centroid-distance separation score, Isolation Forest and novelty-mode LOF.

## KDD and CRISP-DM

| KDD stage | CRISP-DM stage | HELIOS implementation |
| --- | --- | --- |
| Selection | Scientific and data understanding | Define the prediction unit, target and archive eligibility. Verify integrity and source schema. |
| Cleaning | Data preparation | Validate cadence and types, resolve within-window duplicate timestamps and mask untrusted magnetic measurements. |
| Transformation | Data preparation | Compute window-local statistics, derive training-only quantiles and build chronological splits. |
| Data mining | Modeling | Statistical selection, PCA, Apriori, FP-Growth, PrefixSpan, clustering, anomaly detection and classification. |
| Interpretation | Evaluation and deployment | Temporal validation, held-out ablation, exact TreeSHAP, research reports and retrospective Streamlit replay. |

## Scientific limitations

Within-partition windows overlap and a single flare can label many rows. Window-level prevalence, rule support, metrics and sample sizes describe windows. HARP-block resampling estimates uncertainty under a patch-level grouping assumption. It cannot resolve correlated eruptions across patches or unmeasured solar-cycle effects. The holdout covers one late interval of solar cycle 24. SHARP metadata and catalog annotations reflect the released dataset and its verification process. Calibration and live operational timeliness were outside the historical protocol.
