# Experiment verification

## Pattern mining

Apriori and FP-Growth agree exactly on 517 itemsets and 256 unique
antecedent–consequent pairs using tail-aware 4-level discovery discretization. The audit independently matched
each rule and all 59 sequential records on discovery and validation windows.

The grid retains 11 major-outcome rules. The highest validated M/X rule
was **ABSNJZH__range=Extreme + R_VALUE__max=Extreme**, with 18.43× lift, 39.09%
confidence and 1,650 validation matches.

## Clusters and anomaly scores

K-Means selected k=4 in 20D skew-aware PCA space
(silhouette 0.1559). Six 80%-HARP samples yielded median adjusted Rand
0.812 and minimum 0.665. Regime 1
had historical M/X prevalence 14.51% in 641 assigned
discovery windows.

| algorithm | clusters | assigned_fraction | noise_fraction | silhouette | davies_bouldin | calinski_harabasz |
| --- | --- | --- | --- | --- | --- | --- |
| K-Means | 4 | 1 | 0 | 0.1559 | 2.008 | 1402 |
| Hierarchical | 4 | 1 | 0 | 0.1051 | 2.304 | 1180 |
| DBSCAN | 2 | 0.9108 | 0.08917 | 0.4017 | 0.684 | 86.48 |
| HDBSCAN | 2 | 0.9724 | 0.02758 | 0.4442 | 1 | 316 |

Isolation Forest and novelty LOF use frozen Partition-1 95th-percentile thresholds when evaluating Partition 4
validation anomalies (zero validation quantile leakage). [Clustering details](CLUSTERING_REPORT.md)

## Classifiers, calibration, and ablation

Logistic · Unweighted has the highest validation average precision (**0.5369**).
It recorded **0.5268** test AP. Both TSS-optimal and HSS-optimal thresholds, plus
Platt-calibrated Brier / BSS scores, were independently verified.

| model | average_precision | tss | hss_at_hss | precision_at_hss | f1_at_hss | brier_calibrated | bss_calibrated | roc_auc | tp | fp | fn | tn |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Logistic · Unweighted | 0.5268 | 0.8248 | 0.4867 | 0.5468 | 0.4928 | 0.008721 | 0.3273 | 0.977 | 870 | 4015 | 120 | 70360 |
| Model C · Integrated | 0.5253 | 0.8454 | 0.4329 | 0.354 | 0.4422 | 0.008824 | 0.3194 | 0.9727 | 897 | 4514 | 93 | 69861 |
| XGBoost · Tuned | 0.5112 | 0.8166 | 0.5122 | 0.5393 | 0.5184 | 0.008882 | 0.3149 | 0.9705 | 867 | 4398 | 123 | 69977 |
| Model A · Conventional | 0.5112 | 0.8166 | 0.5122 | 0.5393 | 0.5184 | 0.008882 | 0.3149 | 0.9705 | 867 | 4398 | 123 | 69977 |
| Logistic · Undersampled | 0.5069 | 0.8607 | 0.457 | 0.5256 | 0.4633 | 0.008967 | 0.3083 | 0.9759 | 925 | 5474 | 65 | 68901 |
| XGBoost · Unweighted | 0.5034 | 0.8296 | 0.49 | 0.4878 | 0.4968 | 0.008893 | 0.314 | 0.969 | 898 | 5763 | 92 | 68612 |
| Model B · Patterns | 0.5023 | 0.8438 | 0.4613 | 0.4065 | 0.4695 | 0.008931 | 0.3111 | 0.9703 | 908 | 5455 | 82 | 68920 |
| Logistic regression | 0.5007 | 0.8651 | 0.4654 | 0.539 | 0.4716 | 0.009024 | 0.3039 | 0.9751 | 922 | 4921 | 68 | 69454 |
| LDA | 0.4116 | 0.7369 | 0.3903 | 0.5031 | 0.3966 | 0.009743 | 0.2484 | 0.9709 | 771 | 3115 | 219 | 71260 |
| Random forest | 0.3802 | 0.8432 | 0.423 | 0.3542 | 0.4323 | 0.009786 | 0.2451 | 0.9668 | 920 | 6403 | 70 | 67972 |
| SVM | 0.3044 | 0.8343 | 0.3503 | 0.2968 | 0.3607 | 0.01058 | 0.1839 | 0.9644 | 967 | 10593 | 23 | 63782 |
| Decision tree | 0.2928 | 0.7653 | 0.4342 | 0.4532 | 0.4415 | 0.01104 | 0.1482 | 0.8923 | 819 | 4608 | 171 | 69767 |
| KNN | 0.07839 | 0.3715 | 0.2165 | 0.1774 | 0.2298 | 0.01229 | 0.05216 | 0.688 | 393 | 1898 | 597 | 72477 |
| Majority class | 0.01314 | 0 | 0 | 0 | 0 | 0.01303 | -0.005028 | 0.5 | 0 | 0 | 990 | 74375 |

The paired XGBoost comparison uses identical regularized hyperparameters, fit population, and chronological protocol.

| split | model | n_features | n_windows | average_precision | tss | hss_at_hss | bss_calibrated |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Validation | Model A · Conventional | 12 | 50732 | 0.4564 | 0.8267 | 0.4783 | 0.2743 |
| Test | Model A · Conventional | 12 | 75365 | 0.5112 | 0.8166 | 0.5122 | 0.3149 |
| Validation | Model B · Patterns | 26 | 50732 | 0.4357 | 0.8251 | 0.4707 | 0.2696 |
| Test | Model B · Patterns | 26 | 75365 | 0.5023 | 0.8438 | 0.4613 | 0.3111 |
| Validation | Model C · Integrated | 33 | 50732 | 0.448 | 0.8214 | 0.4754 | 0.2782 |
| Test | Model C · Integrated | 33 | 75365 | 0.5253 | 0.8454 | 0.4329 | 0.3194 |

| contrast | lower_95 | upper_95 | bootstrap_replicates | harp_groups |
| --- | --- | --- | --- | --- |
| B − A | -0.04617 | 0.0223 | 250 | 758 |
| C − A | -0.0231 | 0.05212 | 250 | 758 |
| C − B | -0.006867 | 0.05396 | 250 | 758 |
