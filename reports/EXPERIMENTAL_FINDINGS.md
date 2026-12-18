# Experimental findings

The integrated model **increased held-out average precision** by 0.0140
relative to the conventional ablation. At the HSS-optimal operating point, HSS changed by -0.0793,
precision by -0.1853, and F1 by -0.0762; calibrated BSS changed
by +0.0045.

| model | average_precision | tss | hss_at_hss | precision_at_hss | f1_at_hss | brier_calibrated | bss_calibrated | roc_auc | fit_windows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Model A · Conventional | 0.5112 | 0.8166 | 0.5122 | 0.5393 | 0.5184 | 0.008882 | 0.3149 | 0.9705 | 129280 |
| Model B · Patterns | 0.5023 | 0.8438 | 0.4613 | 0.4065 | 0.4695 | 0.008931 | 0.3111 | 0.9703 | 129280 |
| Model C · Integrated | 0.5253 | 0.8454 | 0.4329 | 0.354 | 0.4422 | 0.008824 | 0.3194 | 0.9727 | 129280 |

Paired 95% percentile intervals resample HARP groups with replacement and keep each group's overlapping
windows and predictions together. C versus A estimates the combined effect in this experimental setup.

| contrast | lower_95 | upper_95 | bootstrap_replicates | harp_groups |
| --- | --- | --- | --- | --- |
| B − A | -0.04617 | 0.0223 | 250 | 758 |
| C − A | -0.0231 | 0.05212 | 250 | 758 |
| C − B | -0.006867 | 0.05396 | 250 | 758 |

**Logistic · Unweighted** led validation with 0.5369 AP. It recorded 0.5268
AP, 0.825 TSS, 0.487 HSS (at HSS threshold), and 0.327
calibrated BSS on the held-out partition (prevalence 1.31%).

## Slice-based error analysis (Model C · Held-out Test)

| slice_type | slice_value | windows | positives | average_precision | recall_tss | recall_hss | fpr_hss | hss_at_hss |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Flare class | B | 5924 | 0 | — | — | — | 0.01671 | — |
| Flare class | C | 5763 | 0 | — | — | — | 0.1506 | — |
| Flare class | FQ | 62688 | 0 | — | — | — | 0.001547 | — |
| Flare class | M | 971 | 971 | — | 0.9042 | 0.5808 | — | — |
| Flare class | X | 19 | 19 | — | 1 | 1 | — | — |
| Limb angle | Disk center (<45°) | 58180 | 554 | 0.5184 | 0.9206 | 0.5975 | 0.01147 | 0.4211 |
| Limb angle | Mid-disk (45°–65°) | 16110 | 390 | 0.5544 | 0.8872 | 0.5897 | 0.02246 | 0.457 |
| Limb angle | Near limb (≥65°) | 1075 | 46 | 0.4115 | 0.8913 | 0.4783 | 0.04859 | 0.3383 |
| Solar-cycle year | 2015 | 46146 | 732 | 0.4551 | 0.8975 | 0.5451 | 0.01834 | 0.3943 |
| Solar-cycle year | 2016 | 11752 | 107 | 0.6857 | 1 | 0.6729 | 0.007042 | 0.5469 |
| Solar-cycle year | 2017 | 12861 | 151 | 0.7196 | 0.8808 | 0.7417 | 0.01172 | 0.5368 |
| Solar-cycle year | 2018 | 4606 | 0 | — | — | — | 0 | — |

## What the mined signals captured

256 association rules and 59 sequential patterns were exported.
The discovery M/X rule with highest lift was **ABSNJZH__range=Extreme + R_VALUE__min=Extreme**, with lift
20.60 in discovery (47 HARPs) and 17.76 in validation.
The K-Means comparison found 4 magnetic regimes in 20D skew-aware PCA space.
DBSCAN assigned 91.1% of the discovery sample and
HDBSCAN assigned 97.2%.

[Held-out ablation](../results/figures/ablation.png) · [Calibration reliability](../results/figures/test_calibration.png) · [Test PR curves](../results/figures/test_precision_recall.png)

## Limits and follow-up

The benchmark covers one late solar-cycle 24 holdout with overlapping windows. Testing on Solar Cycle 25 data
would further validate cross-cycle calibration and pattern stability.
