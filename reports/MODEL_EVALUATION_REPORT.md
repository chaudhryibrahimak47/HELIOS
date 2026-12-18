# Model evaluation

All pipelines apply training-only median imputation and Skew-Aware SignedLog + Standard scaling before classification.
XGBoost hyperparameters (`scale_pos_weight`, `max_depth`, `min_child_weight`, `reg_lambda`, `colsample_bytree`) are tuned
on Partition 2–3 → Partition 4 conventional features and held identical across Ablation Models A, B, and C.

Two Partition-4 operating points are reported for every classifier:
- **TSS-optimal threshold** (maximizing $\text{TPR} - \text{FPR}$, favoring high recall).
- **HSS-optimal threshold** (maximizing Heidke Skill Score, balancing precision and recall under 1–2% prevalence).

Post-hoc **Platt (sigmoid) probability calibration** is evaluated out-of-fold by HARP on Partition 4 and applied frozen to
Partition 5 held-out test scores to report calibrated Brier score and Brier Skill Score (BSS).

## Validation

| model | average_precision | tss | hss_at_hss | precision_at_hss | f1_at_hss | brier_calibrated | bss_calibrated | roc_auc | fit_windows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Logistic · Unweighted | 0.5369 | 0.835 | 0.5115 | 0.5154 | 0.522 | 0.01388 | 0.3314 | 0.9734 | 129280 |
| Logistic · Undersampled | 0.5185 | 0.8318 | 0.5077 | 0.5067 | 0.5184 | 0.01391 | 0.3299 | 0.9738 | 12950 |
| Logistic regression | 0.5132 | 0.8374 | 0.5021 | 0.5004 | 0.5129 | 0.01403 | 0.3241 | 0.9727 | 129280 |
| LDA | 0.4995 | 0.818 | 0.4449 | 0.4691 | 0.4563 | 0.0147 | 0.2917 | 0.9687 | 129280 |
| XGBoost · Tuned | 0.4564 | 0.8267 | 0.4783 | 0.5039 | 0.489 | 0.01507 | 0.2743 | 0.9675 | 129280 |
| Model A · Conventional | 0.4564 | 0.8267 | 0.4783 | 0.5039 | 0.489 | 0.01507 | 0.2743 | 0.9675 | 129280 |
| Model C · Integrated | 0.448 | 0.8214 | 0.4754 | 0.3951 | 0.4892 | 0.01498 | 0.2782 | 0.969 | 129280 |
| XGBoost · Unweighted | 0.4451 | 0.8352 | 0.463 | 0.4679 | 0.4746 | 0.01528 | 0.264 | 0.9679 | 129280 |
| Model B · Patterns | 0.4357 | 0.8251 | 0.4707 | 0.4192 | 0.4837 | 0.01516 | 0.2696 | 0.9676 | 129280 |
| Random forest | 0.402 | 0.8234 | 0.4115 | 0.3486 | 0.4268 | 0.01614 | 0.2227 | 0.9616 | 129280 |
| SVM | 0.3505 | 0.7717 | 0.4059 | 0.3382 | 0.4216 | 0.01665 | 0.1981 | 0.9552 | 16096 |
| Decision tree | 0.2918 | 0.7376 | 0.4074 | 0.4443 | 0.4192 | 0.01777 | 0.1439 | 0.883 | 129280 |
| KNN | 0.108 | 0.4408 | 0.2587 | 0.2083 | 0.2799 | 0.01972 | 0.05004 | 0.7208 | 16096 |
| Majority class | 0.02121 | 0 | 0 | 0 | 0 | 0.02076 | 3.331e-16 | 0.5 | 129280 |

## Held-out test

| model | average_precision | tss | hss_at_hss | precision_at_hss | f1_at_hss | brier_calibrated | bss_calibrated | roc_auc | fit_windows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Logistic · Unweighted | 0.5268 | 0.8248 | 0.4867 | 0.5468 | 0.4928 | 0.008721 | 0.3273 | 0.977 | 129280 |
| Model C · Integrated | 0.5253 | 0.8454 | 0.4329 | 0.354 | 0.4422 | 0.008824 | 0.3194 | 0.9727 | 129280 |
| XGBoost · Tuned | 0.5112 | 0.8166 | 0.5122 | 0.5393 | 0.5184 | 0.008882 | 0.3149 | 0.9705 | 129280 |
| Model A · Conventional | 0.5112 | 0.8166 | 0.5122 | 0.5393 | 0.5184 | 0.008882 | 0.3149 | 0.9705 | 129280 |
| Logistic · Undersampled | 0.5069 | 0.8607 | 0.457 | 0.5256 | 0.4633 | 0.008967 | 0.3083 | 0.9759 | 12950 |
| XGBoost · Unweighted | 0.5034 | 0.8296 | 0.49 | 0.4878 | 0.4968 | 0.008893 | 0.314 | 0.969 | 129280 |
| Model B · Patterns | 0.5023 | 0.8438 | 0.4613 | 0.4065 | 0.4695 | 0.008931 | 0.3111 | 0.9703 | 129280 |
| Logistic regression | 0.5007 | 0.8651 | 0.4654 | 0.539 | 0.4716 | 0.009024 | 0.3039 | 0.9751 | 129280 |
| LDA | 0.4116 | 0.7369 | 0.3903 | 0.5031 | 0.3966 | 0.009743 | 0.2484 | 0.9709 | 129280 |
| Random forest | 0.3802 | 0.8432 | 0.423 | 0.3542 | 0.4323 | 0.009786 | 0.2451 | 0.9668 | 129280 |
| SVM | 0.3044 | 0.8343 | 0.3503 | 0.2968 | 0.3607 | 0.01058 | 0.1839 | 0.9644 | 16096 |
| Decision tree | 0.2928 | 0.7653 | 0.4342 | 0.4532 | 0.4415 | 0.01104 | 0.1482 | 0.8923 | 129280 |
| KNN | 0.07839 | 0.3715 | 0.2165 | 0.1774 | 0.2298 | 0.01229 | 0.05216 | 0.688 | 16096 |
| Majority class | 0.01314 | 0 | 0 | 0 | 0 | 0.01303 | -0.005028 | 0.5 | 129280 |

## XGBoost regularization & weight tuning (Partition 4)

| weight | max_depth | min_child_weight | reg_lambda | colsample_bytree | validation_ap | validation_tss | validation_hss | seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6.99 | 3 | 25 | 15 | 0.7 | 0.4564 | 0.8267 | 0.4783 | 3.659 |
| 6.99 | 3 | 15 | 8 | 0.8 | 0.453 | 0.827 | 0.4826 | 1.846 |
| 1 | 4 | 15 | 8 | 0.8 | 0.4501 | 0.8327 | 0.4634 | 2.294 |
| 1 | 3 | 20 | 12 | 0.7 | 0.4495 | 0.8366 | 0.4772 | 2.178 |
| 6.99 | 4 | 20 | 12 | 0.8 | 0.4435 | 0.8285 | 0.4678 | 3.937 |
| 1 | 3 | 12 | 5 | 0.8 | 0.4385 | 0.8392 | 0.4641 | 2.424 |
| 48.92 | 3 | 20 | 12 | 0.7 | 0.4236 | 0.8275 | 0.481 | 2.707 |

## Linear (LDA) paired ablation

| model | split | n_features | average_precision | tss | hss_at_hss | bss_calibrated |
| --- | --- | --- | --- | --- | --- | --- |
| LDA A · Conventional | Validation | 12 | 0.4995 | 0.818 | 0.4449 | 0.2917 |
| LDA A · Conventional | Test | 12 | 0.4116 | 0.7369 | 0.3903 | 0.2484 |
| LDA B · Patterns | Validation | 26 | 0.4997 | 0.8549 | 0.519 | 0.2689 |
| LDA B · Patterns | Test | 26 | 0.427 | 0.8033 | 0.4063 | 0.1644 |
| LDA C · Integrated | Validation | 33 | 0.4685 | 0.8462 | 0.494 | 0.2777 |
| LDA C · Integrated | Test | 33 | 0.4207 | 0.7947 | 0.3913 | 0.185 |

Full evaluation tables include accuracy, balanced accuracy, confusion counts, and runtime.
[Class-level report](../results/metrics/classification_reports.csv) · [Slice analysis](../results/metrics/slice_analysis.csv) · [Test PR figure](../results/figures/test_precision_recall.png) · [Test calibration](../results/figures/test_calibration.png)
