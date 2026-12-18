# Preprocessing report

Timestamp checks enforce the 12-minute grid. The quality mask rejected 917,430 row occurrences
according to IS_TMFI. The source also contained 854,396 nonzero SHARP quality rows
and 98,151 X-ray blackout rows. Blank tokens and numeric sentinels are handled separately.
Quality masking occurs before window statistics. Trusted extreme magnetic readings remain eligible.
The 15-trusted-point minimum excluded 0 windows.
The temporal purge and class population are tabulated in [split_population.csv](../results/tables/split_population.csv).

| column | missing_raw | invalid_type | invalid_sentinel | missing_after_quality_mask |
| --- | --- | --- | --- | --- |
| ABSNJZH | 60967 | 0 | 0 | 9.174e+05 |
| EPSX | 167445 | 0 | 0 | 1.019e+06 |
| EPSY | 167445 | 0 | 0 | 1.019e+06 |
| EPSZ | 167445 | 0 | 0 | 1.019e+06 |
| MEANALP | 167445 | 0 | 0 | 1.019e+06 |
| MEANGAM | 167494 | 0 | 0 | 1.019e+06 |
| MEANGBH | 167445 | 0 | 0 | 1.019e+06 |
| MEANGBT | 167445 | 0 | 0 | 1.019e+06 |
| MEANGBZ | 167445 | 0 | 0 | 1.019e+06 |
| MEANJZD | 167445 | 0 | 0 | 1.019e+06 |
| MEANJZH | 167445 | 0 | 0 | 1.019e+06 |
| MEANPOT | 167445 | 0 | 0 | 1.019e+06 |
| MEANSHR | 167445 | 0 | 0 | 1.019e+06 |
| R_VALUE | 60967 | 0 | 0 | 9.174e+05 |
| SAVNCPP | 60967 | 0 | 0 | 9.174e+05 |
| SHRGT45 | 167445 | 0 | 0 | 1.019e+06 |
| TOTBSQ | 60967 | 0 | 0 | 9.174e+05 |
| TOTFX | 60967 | 0 | 0 | 9.174e+05 |
| TOTFY | 60967 | 0 | 0 | 9.174e+05 |
| TOTFZ | 60967 | 0 | 0 | 9.174e+05 |
| TOTPOT | 60967 | 0 | 0 | 9.174e+05 |
| TOTUSJH | 60967 | 0 | 0 | 9.174e+05 |
| TOTUSJZ | 60967 | 0 | 0 | 9.174e+05 |
| USFLUX | 60967 | 0 | 0 | 9.174e+05 |

Window summaries omit untrusted slots while retaining window-level missingness and quality-flag rates as candidate features.
The preprocessing benchmark compares scaling (Standard, Min-Max, Robust, and Skew-Aware SignedLog + Standard) and imputation
(Mean, Median, and 5-NN) strictly fitted on training summaries, evaluated on both natural holdout windows and a controlled
10% MCAR missingness stress-test (`masked_10pct_ap` and `imputation_rmse`). Median imputation followed by Skew-Aware scaling
was frozen for downstream modeling.

| method | fit_windows | validation_windows | missing_before | missing_after | scaled_median | scaled_iqr | validation_ap | masked_10pct_ap | imputation_rmse | seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mean + Standard | 4265 | 4165 | 110 | 0 | -0.1874 | 1.274 | 0.3433 | 0.1869 | 213.1 | 0.08691 |
| Median + Standard | 4265 | 4165 | 110 | 0 | -0.1888 | 1.274 | 0.3433 | 0.1725 | 213.1 | 0.05553 |
| Median + Min-Max | 4265 | 4165 | 110 | 0 | 0.1903 | 0.398 | 0.2625 | 0.224 | 21.87 | 0.03749 |
| Median + Robust | 4265 | 4165 | 110 | 0 | 0.08755 | 1.038 | 0.2565 | 0.23 | 219 | 0.04659 |
| Median + Skew-Aware | 4265 | 4165 | 110 | 0 | -0.1113 | 1.412 | 0.3481 | 0.173 | 8.757 | 0.05815 |
| Skew-Aware + 5-NN | 4265 | 4165 | 110 | 0 | -0.1159 | 1.412 | 0.348 | 0.3191 | 8.706 | 1.367 |
