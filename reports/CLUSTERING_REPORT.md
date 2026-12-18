# Magnetic regimes and anomaly detection

Each model uses the same HARP-grouped 6,527 discovery-window sample across
all 24 SHARP magnetic parameters (mean, std, slope = 72 inputs), compressed via discovery-fitted tail clipping,
median imputation, Skew-Aware SignedLog + Standard scaling, and a 20-component PCA embedding (90% variance).

K-Means minimizes within-group squared deviation across k = 2–8, preferring balanced multi-regime partitions (k ≥ 3
with ≥ 4% minimum cluster share) by silhouette score. Ward hierarchical clustering uses the same embedding with a
220-window illustrative dendrogram. DBSCAN searches k-distance quantiles maximizing silhouette × coverage (≥ 50% floor),
and HDBSCAN searches density scales maximizing silhouette × coverage (≥ 25% floor, ≥ 2 clusters).

| algorithm | sample_windows | embed_dims | seconds | clusters | assigned_fraction | noise_fraction | min_cluster_fraction | silhouette | davies_bouldin | calinski_harabasz |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| K-Means | 6527 | 20 | 0.1773 | 4 | 1 | 0 | 0.09821 | 0.1559 | 2.008 | 1402 |
| Hierarchical | 6527 | 20 | 3.092 | 4 | 1 | 0 | 0.1033 | 0.1051 | 2.304 | 1180 |
| DBSCAN | 6527 | 20 | 0.1484 | 2 | 0.9108 | 0.08917 | 0.003064 | 0.4017 | 0.684 | 86.48 |
| HDBSCAN | 6527 | 20 | 1.561 | 2 | 0.9724 | 0.02758 | 0.01226 | 0.4442 | 1 | 316 |

| cluster | population | flare_prevalence | USFLUX__mean | MEANSHR__mean | TOTPOT__mean |
| --- | --- | --- | --- | --- | --- |
| 0 | 1437 | 0.04941 | 9.26e+21 | 31.76 | 8.351e+22 |
| 1 | 641 | 0.1451 | 9.699e+21 | 35.58 | 9.889e+22 |
| 2 | 1881 | 0 | 4.488e+20 | 22.57 | 1.723e+21 |
| 3 | 2568 | 0 | 1.552e+21 | 22.81 | 5.519e+21 |

Regime IDs describe empirical groupings. Profile prevalence is descriptive and does not imply a
corresponding astrophysical state.

Isolation Forest and novelty-mode LOF are fitted strictly on Partition 1, and their 95th-percentile novelty
thresholds are frozen on Partition 1 before evaluating Partition 4 validation windows (zero validation quantile leakage).

| score | group | discovery_threshold | windows | validation_fraction | major_rate |
| --- | --- | --- | --- | --- | --- |
| isolation_score | Above discovery 95th percentile | 0.5069 | 4830 | 0.09521 | 0.1404 |
| isolation_score | Within discovery 95th percentile | 0.5069 | 45902 | 0.9048 | 0.008671 |
| lof_score | Above discovery 95th percentile | 1.228 | 15649 | 0.3085 | 0.03994 |
| lof_score | Within discovery 95th percentile | 1.228 | 35083 | 0.6915 | 0.01286 |
