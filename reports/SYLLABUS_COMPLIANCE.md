# Syllabus compliance

This matrix distinguishes executed methods, the scientific check, the saved output, and the application view.
The audit combined source inspection, frozen model rescoring, independent rule matching, artifact checks,
and application testing. The status vocabulary also allows **Implemented but requires correction**
for unresolved defects. Findings corrected in the revision are listed in the final technical audit.
[Machine-readable matrix](../results/tables/implementation_audit.csv)

| group | technique | status | execution_evidence | application | mathematical_and_scientific_check | limitation |
| --- | --- | --- | --- | --- | --- | --- |
| Methodology | KDD | Implemented and verified | METHODOLOGY.md | Research Findings | Executed selection, cleaning, transformation, mining and interpretation. |  |
| Methodology | CRISP-DM | Implemented and verified | METHODOLOGY.md | Research Findings | Maps scientific understanding, data preparation, modeling, evaluation and deployment. |  |
| Preprocessing | Missing values | Implemented and verified | column_quality.csv | Data Observatory | IS_TMFI masks untrusted samples before cadence-aware summaries. |  |
| Preprocessing | Standardization | Implemented and verified | preprocessing_comparison.csv | Data Observatory | Recomputed saved training scaler means and variances on eligible fit rows. |  |
| Preprocessing | Min-Max normalization | Implemented and verified | preprocessing_comparison.csv | Data Observatory | Fitted training minimum and range, with later-window summary and AP. |  |
| Preprocessing | Robust scaling | Implemented and verified | preprocessing_comparison.csv | Data Observatory | Training median and IQR alternative. |  |
| Preprocessing | Discretization | Implemented and verified | discretization.csv | Pattern Discovery | Independently reproduced the discovery tertiles for scalar and sequence inputs. |  |
| Statistics | Pearson correlation | Implemented and verified | pearson.csv | Feature Intelligence | Linear feature correlation fitted within partition 2. |  |
| Statistics | Spearman correlation | Implemented and verified | spearman.csv | Feature Intelligence | Rank correlation measures monotonic association within partition 2. |  |
| Statistics | Chi-square | Implemented and verified | chi_square.csv | Feature Intelligence | One sampled window per HARP, train-defined bins, sparse-cell Monte Carlo and BH correction. |  |
| Statistics | Mutual information | Implemented and verified | mutual_information.csv | Feature Intelligence | Nonlinear univariate relevance ranking computed on partition 2. |  |
| Feature selection | Filter methods | Implemented and verified | feature_selection.csv | Feature Intelligence | Pearson and Spearman redundancy and statistical relevance baselines. |  |
| Feature selection | Sequential Forward Selection | Implemented and verified | feature_selection.csv | Feature Intelligence | Greedy additions using partition 3 AP with partition 2 fitting. |  |
| Feature selection | Sequential Backward Selection | Implemented and verified | feature_selection.csv | Feature Intelligence | Greedy removals under the same inner protocol. |  |
| Feature selection | L1 regularization | Implemented and verified | feature_selection.csv | Feature Intelligence | Selects nonzero train-fitted logistic coefficients. |  |
| Feature selection | L2 regularization | Implemented and verified | feature_selection.csv | Feature Intelligence | Ranks absolute L2-shrunk coefficients without assuming sparsity. |  |
| Feature selection | Extra Trees and Random Forest | Implemented and verified | feature_selection.csv and selected.json | Feature Intelligence | Training-only impurity rankings. The Extra Trees subset won eligible comparison. |  |
| Feature selection | Genetic Algorithm | Implemented and verified | feature_selection.csv | Feature Intelligence | Bounded population, crossover and mutation over fixed-size subsets. |  |
| Feature selection | Particle Swarm Optimization | Implemented and verified | feature_selection.csv | Feature Intelligence | Bounded particle updates mapped to fixed-size subsets. |  |
| Feature selection | PCA | Implemented and verified | pca_variance.csv and pca_projection.parquet | Feature Intelligence | Orthogonal training projection and separate inner validation display. |  |
| Pattern mining | Apriori | Implemented and verified | frequent_itemsets.csv | Pattern Discovery | Candidate joins and downward-closure pruning. Counts agree with FP-Growth. |  |
| Pattern mining | FP-Growth | Implemented and verified | frequent_itemsets.csv | Pattern Discovery | FP-tree and weighted conditional prefixes. Counts agree with Apriori. |  |
| Pattern mining | Support, confidence and lift | Implemented and verified | association_rules.csv | Pattern Discovery | Recomputed rule metrics from discovery and validation occurrence counts. |  |
| Pattern mining | Boolean and quantitative rules | Implemented and verified | association_rules.csv and discretization.csv | Pattern Discovery | Boolean item membership encodes training-tertile membership. |  |
| Pattern mining | Multidimensional rules | Implemented and verified | association_rules.csv | Pattern Discovery | Multiple magnetic variables can appear in antecedents. |  |
| Pattern mining | Multilevel flare hierarchy | Implemented and verified | association_rules.csv | Pattern Discovery | Major versus non-major at the broad level and GOES classes at the fine level. |  |
| Pattern mining | PrefixSpan | Implemented and verified | sequential_patterns.csv | Pattern Discovery | Projected prefix growth allows gaps. Combination enumeration verified occurrence counts. |  |
| Pattern mining | Contiguous sequential patterns | Implemented and verified | sequential_patterns.csv | Pattern Discovery | N-grams require adjacent states. Direct slices reproduced the counts. |  |
| Clustering | K-Means | Implemented and verified | kmeans_elbow.csv and kmeans_stability_audit.csv | Magnetic Regime Explorer | Discovery silhouette selected k=2. Assignment profiles and HARP stability audited. |  |
| Clustering | Agglomerative hierarchical clustering | Implemented and verified | dendrogram.csv and comparison.csv | Magnetic Regime Explorer | Ward linkage on standardized magnetic inputs and a seeded illustrative dendrogram. |  |
| Clustering | DBSCAN | Implemented and verified | dbscan_search.csv and dbscan_point_types.csv | Magnetic Regime Explorer | Coverage-weighted k-distance search with verified noise accounting. |  |
| Clustering | HDBSCAN | Implemented and verified | hdbscan_search.csv and profiles.csv | Magnetic Regime Explorer | Density hierarchy with coverage-aware search, noise and membership strength. |  |
| Clustering | Cluster metrics and profiling | Implemented and verified | comparison.csv and profiles.csv | Magnetic Regime Explorer | Silhouette, Davies–Bouldin and Calinski–Harabasz use fitted-space assigned rows. |  |
| Anomaly detection | Isolation Forest | Implemented and verified | validation_anomalies.parquet and anomaly_summary.csv | Magnetic Regime Explorer | Negated score_samples reproduced for 1,200 unseen examples. |  |
| Anomaly detection | Local Outlier Factor | Implemented and verified | validation_anomalies.parquet and anomaly_summary.csv | Magnetic Regime Explorer | Novelty-mode negated score_samples reproduced for 1,200 unseen examples. |  |
| Anomaly detection | Density noise | Implemented and verified | dbscan_point_types.csv and comparison.csv | Magnetic Regime Explorer | Noise label -1 and assignment coverage reported separately. |  |
| Classification | Logistic Regression | Implemented and verified | classification.csv and classifier_01–03.joblib | Flare Prediction | Weighted, unweighted and undersampled logistic models rescored. |  |
| Classification | Linear Discriminant Analysis | Implemented and verified | classification.csv and classifier_04.joblib | Flare Prediction | Shrinkage covariance LDA wins chronological validation AP. |  |
| Classification | K-Nearest Neighbors | Implemented and verified | classification.csv and classifier_05.joblib | Flare Prediction | Distance-weighted voting on a documented training subset. |  |
| Classification | Decision Tree | Implemented and verified | classification.csv and classifier_06.joblib | Flare Prediction | Bounded-depth class-weighted tree rescored. |  |
| Classification | Random Forest | Implemented and verified | classification.csv and classifier_07.joblib | Flare Prediction | Balanced forest rescored. |  |
| Classification | Support Vector Machine | Implemented and verified | classification.csv and classifier_08.joblib | Flare Prediction | RBF trained on a documented training subset. Outputs are decision margins. |  |
| Classification | XGBoost | Implemented and verified | classification.csv and classifier_09–13.joblib | Flare Prediction | CPU histogram, unweighted, tuned and three ablation configurations. |  |
| Classification | Majority-class baseline | Implemented and verified | classification.csv and classifier_00.joblib | Flare Prediction | Every test prediction is non-major at 0.5. |  |
| Evaluation | Classification metrics and thresholds | Implemented and verified | verified_classification.csv | Flare Prediction | Independent confusion counts plus accuracy, balanced accuracy, precision, recall, F1, ROC-AUC, AP, MCC, TSS and HSS. |  |
| Evaluation | Class imbalance | Implemented and verified | verified_partitions.csv and classification.csv | Data Observatory and Flare Prediction | Natural validation and test prevalence, weighting and train-only resampling. |  |
| Evaluation | Integrated feature enrichment | Implemented and verified | test_context.parquet and model_patterns.csv | Flare Prediction | Rebuilt every held-out magnetic, pattern, regime and anomaly input. |  |
| Evaluation | Paired ablation | Implemented and verified | ablation.csv and ablation_harp_intervals.csv | Flare Prediction and Mission Control | Identical fit population and hyperparameters, with paired HARP uncertainty. |  |
| Preprocessing | Mean, median and KNN imputation | Implemented and verified | preprocessing_comparison.csv | Data Observatory | Evaluated on natural holdout and 10% MCAR stress-test (masked AP & imputation RMSE) | Natural holdout summaries have zero missingness; controlled 10% masking distinguishes Mean, Median, and 5-NN. |
| Evaluation | Brier score for calibrated probabilities | Implemented and verified | classification.csv and test_calibration.png | Flare Prediction | Platt (sigmoid) calibration fitted on P4 (OOF by HARP) and evaluated on P5 test | Calibration reliability reflects late Solar Cycle 24 prevalence drift. |
| Evaluation | Slice-based error analysis | Implemented and verified | slice_analysis.csv | Research Findings | Held-out P5 metrics stratified by flare class (M vs X), limb angle, and solar-cycle year | Evaluates within-cycle subgroups; prospective Solar Cycle 25 remains outside this archive. |
| Extension | Prospective solar-cycle validation | Missing | One chronological test era | Research Findings | Requires a later independent dataset | Optional extension beyond this historical benchmark. |
