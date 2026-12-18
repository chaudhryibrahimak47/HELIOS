# Statistical analysis and feature selection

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

| method | n_features | unique_parameters | dynamic_features | max_abs_corr | reduction | linear_val_ap | tree_val_ap | validation_ap | seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SFS | 12 | 8 | 5 | 0.8483 | 0.9589 | 0.4372 | 0.4154 | 0.4263 | 26.93 |
| Particle swarm | 12 | 10 | 2 | 0.8516 | 0.9589 | 0.4572 | 0.3932 | 0.4252 | 29.59 |
| Genetic algorithm | 12 | 10 | 4 | 0.8472 | 0.9589 | 0.4682 | 0.3641 | 0.4162 | 56.87 |
| Spearman filter | 12 | 9 | 5 | 0.847 | 0.9589 | 0.4146 | 0.3669 | 0.3908 | 0.479 |
| Mutual information | 12 | 9 | 5 | 0.847 | 0.9589 | 0.4146 | 0.3669 | 0.3908 | 0.002355 |
| SBS | 12 | 10 | 2 | 0.8121 | 0.9589 | 0.4504 | 0.3311 | 0.3907 | 45.73 |
| Extra Trees (unpruned) | 12 | 6 | 2 | 0.9994 | 0.9589 | 0.4382 | 0.3432 | 0.3907 | 0.656 |
| Chi-square | 12 | 12 | 7 | 0.8462 | 0.9589 | 0.382 | 0.3098 | 0.3459 | 0.4416 |
| Random Forest | 12 | 10 | 4 | 0.8447 | 0.9589 | 0.3725 | 0.2717 | 0.3221 | 0.7719 |
| Pearson filter | 12 | 11 | 11 | 0.9656 | 0.9589 | 0.3911 | 0.2363 | 0.3137 | 0.7418 |
| All magnetic | 292 | 26 | 168 | 0.9997 | 0 | 0.2654 | 0.3056 | 0.2855 | 12.15 |
| Extra Trees | 12 | 11 | 4 | 0.8396 | 0.9589 | 0.2905 | 0.2427 | 0.2666 | 0.8316 |
| L1 logistic | 108 | 26 | 72 | 0.999 | 0.6301 | 0.2458 | 0.2817 | 0.2638 | 37.89 |
| L2 coefficient ranking | 12 | 10 | 7 | 0.848 | 0.9589 | 0.2865 | 0.2249 | 0.2557 | 5.759 |

**Selected by SFS** with inner AP 0.4263.
R_VALUE__min, MEANGBH__min, MEANGBH__max, EPSY__range, MEANJZD__max_step, EPSZ__max, EPSY__min, R_VALUE__max_step, MEANPOT__max_step, MEANPOT__max, MEANGAM__max_step, MEANGBZ__max.

| feature | chi_square | p_value | min_expected | assumptions_met | regions | p_method | bh_adjusted_p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SHRGT45__max_step | 4.828 | 0.1678 | 0.1724 | False | 174 | Fixed-margin Monte Carlo | 0.3723 |
| MEANALP__range | 4.828 | 0.1678 | 0.1724 | False | 174 | Fixed-margin Monte Carlo | 0.3723 |
| MEANGBT__range | 4.828 | 0.1678 | 0.1724 | False | 174 | Fixed-margin Monte Carlo | 0.3723 |
| MEANGBH__iqr | 4.828 | 0.1678 | 0.1724 | False | 174 | Fixed-margin Monte Carlo | 0.3723 |
| MEANGBZ__std | 4.64 | 0.1734 | 0.1782 | False | 174 | Fixed-margin Monte Carlo | 0.3723 |
| EPSX__std | 4.64 | 0.1734 | 0.1782 | False | 174 | Fixed-margin Monte Carlo | 0.3723 |
| EPSX__iqr | 4.64 | 0.1734 | 0.1782 | False | 174 | Fixed-margin Monte Carlo | 0.3723 |
| MEANGBH__range | 4.64 | 0.1734 | 0.1782 | False | 174 | Fixed-margin Monte Carlo | 0.3723 |

PCA orthogonally projects standardized variance. Its cumulative profile is exported with the component
loadings and a sampled two-component validation visualization.

| inputs | validation_ap | linear_val_ap | tree_val_ap |
| --- | --- | --- | --- |
| First 12 components (Skew-Aware PCA) | 0.2993 | 0.3712 | 0.2273 |
| SFS | 0.4263 | 0.4372 | 0.4154 |
