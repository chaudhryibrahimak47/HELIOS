# Feature engineering

Computed 312 magnetic summaries across all 24 SHARP parameters, 4 window quality/heliocentric summaries (`window__missing_rate`, `window__quality_nonzero_rate`, `HC_ANGLE__mean`, `HC_ANGLE__max`), and 16 segment medians. Levels represent intensity, dispersion represents variability, and first-to-last and OLS slopes represent evolution. The slope is Cov(t, x) / Var(t) on eligible samples. Step differences use adjacent 12-minute observations only. The four segment medians preserve temporal order for tail-aware discretization. AREA_ACR is absent from the provided schema. Flare histories exist through both NOAA and location association, and were excluded from predictors because catalog annotation availability at historical issue times is unverified.

| feature | source | calculation | role |
| --- | --- | --- | --- |
| USFLUX__mean | USFLUX | Arithmetic mean of eligible samples | window summary |
| USFLUX__median | USFLUX | 50th percentile of eligible samples | window summary |
| USFLUX__std | USFLUX | Population standard deviation | window summary |
| USFLUX__min | USFLUX | Smallest eligible value | window summary |
| USFLUX__max | USFLUX | Largest eligible value | window summary |
| USFLUX__range | USFLUX | Maximum minus minimum | window summary |
| USFLUX__iqr | USFLUX | 75th percentile minus 25th percentile | window summary |
| USFLUX__slope | USFLUX | Least-squares slope against elapsed hours | window summary |
| USFLUX__change | USFLUX | Last eligible value minus first eligible value | window summary |
| USFLUX__last | USFLUX | Last eligible value | window summary |
| USFLUX__volatility | USFLUX | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| USFLUX__max_step | USFLUX | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| USFLUX__missing | USFLUX | Fraction of cadence slots with no eligible measurement | window summary |
| TOTUSJH__mean | TOTUSJH | Arithmetic mean of eligible samples | window summary |
| TOTUSJH__median | TOTUSJH | 50th percentile of eligible samples | window summary |
| TOTUSJH__std | TOTUSJH | Population standard deviation | window summary |
| TOTUSJH__min | TOTUSJH | Smallest eligible value | window summary |
| TOTUSJH__max | TOTUSJH | Largest eligible value | window summary |
| TOTUSJH__range | TOTUSJH | Maximum minus minimum | window summary |
| TOTUSJH__iqr | TOTUSJH | 75th percentile minus 25th percentile | window summary |
| TOTUSJH__slope | TOTUSJH | Least-squares slope against elapsed hours | window summary |
| TOTUSJH__change | TOTUSJH | Last eligible value minus first eligible value | window summary |
| TOTUSJH__last | TOTUSJH | Last eligible value | window summary |
| TOTUSJH__volatility | TOTUSJH | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| TOTUSJH__max_step | TOTUSJH | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| TOTUSJH__missing | TOTUSJH | Fraction of cadence slots with no eligible measurement | window summary |
| TOTPOT__mean | TOTPOT | Arithmetic mean of eligible samples | window summary |
| TOTPOT__median | TOTPOT | 50th percentile of eligible samples | window summary |
| TOTPOT__std | TOTPOT | Population standard deviation | window summary |
| TOTPOT__min | TOTPOT | Smallest eligible value | window summary |
| TOTPOT__max | TOTPOT | Largest eligible value | window summary |
| TOTPOT__range | TOTPOT | Maximum minus minimum | window summary |
| TOTPOT__iqr | TOTPOT | 75th percentile minus 25th percentile | window summary |
| TOTPOT__slope | TOTPOT | Least-squares slope against elapsed hours | window summary |
| TOTPOT__change | TOTPOT | Last eligible value minus first eligible value | window summary |
| TOTPOT__last | TOTPOT | Last eligible value | window summary |
| TOTPOT__volatility | TOTPOT | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| TOTPOT__max_step | TOTPOT | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| TOTPOT__missing | TOTPOT | Fraction of cadence slots with no eligible measurement | window summary |
| TOTUSJZ__mean | TOTUSJZ | Arithmetic mean of eligible samples | window summary |
| TOTUSJZ__median | TOTUSJZ | 50th percentile of eligible samples | window summary |
| TOTUSJZ__std | TOTUSJZ | Population standard deviation | window summary |
| TOTUSJZ__min | TOTUSJZ | Smallest eligible value | window summary |
| TOTUSJZ__max | TOTUSJZ | Largest eligible value | window summary |
| TOTUSJZ__range | TOTUSJZ | Maximum minus minimum | window summary |
| TOTUSJZ__iqr | TOTUSJZ | 75th percentile minus 25th percentile | window summary |
| TOTUSJZ__slope | TOTUSJZ | Least-squares slope against elapsed hours | window summary |
| TOTUSJZ__change | TOTUSJZ | Last eligible value minus first eligible value | window summary |
| TOTUSJZ__last | TOTUSJZ | Last eligible value | window summary |
| TOTUSJZ__volatility | TOTUSJZ | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| TOTUSJZ__max_step | TOTUSJZ | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| TOTUSJZ__missing | TOTUSJZ | Fraction of cadence slots with no eligible measurement | window summary |
| MEANSHR__mean | MEANSHR | Arithmetic mean of eligible samples | window summary |
| MEANSHR__median | MEANSHR | 50th percentile of eligible samples | window summary |
| MEANSHR__std | MEANSHR | Population standard deviation | window summary |
| MEANSHR__min | MEANSHR | Smallest eligible value | window summary |
| MEANSHR__max | MEANSHR | Largest eligible value | window summary |
| MEANSHR__range | MEANSHR | Maximum minus minimum | window summary |
| MEANSHR__iqr | MEANSHR | 75th percentile minus 25th percentile | window summary |
| MEANSHR__slope | MEANSHR | Least-squares slope against elapsed hours | window summary |
| MEANSHR__change | MEANSHR | Last eligible value minus first eligible value | window summary |
| MEANSHR__last | MEANSHR | Last eligible value | window summary |
| MEANSHR__volatility | MEANSHR | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| MEANSHR__max_step | MEANSHR | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| MEANSHR__missing | MEANSHR | Fraction of cadence slots with no eligible measurement | window summary |
| MEANGAM__mean | MEANGAM | Arithmetic mean of eligible samples | window summary |
| MEANGAM__median | MEANGAM | 50th percentile of eligible samples | window summary |
| MEANGAM__std | MEANGAM | Population standard deviation | window summary |
| MEANGAM__min | MEANGAM | Smallest eligible value | window summary |
| MEANGAM__max | MEANGAM | Largest eligible value | window summary |
| MEANGAM__range | MEANGAM | Maximum minus minimum | window summary |
| MEANGAM__iqr | MEANGAM | 75th percentile minus 25th percentile | window summary |
| MEANGAM__slope | MEANGAM | Least-squares slope against elapsed hours | window summary |
| MEANGAM__change | MEANGAM | Last eligible value minus first eligible value | window summary |
| MEANGAM__last | MEANGAM | Last eligible value | window summary |
| MEANGAM__volatility | MEANGAM | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| MEANGAM__max_step | MEANGAM | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| MEANGAM__missing | MEANGAM | Fraction of cadence slots with no eligible measurement | window summary |
| MEANGBT__mean | MEANGBT | Arithmetic mean of eligible samples | window summary |
| MEANGBT__median | MEANGBT | 50th percentile of eligible samples | window summary |
| MEANGBT__std | MEANGBT | Population standard deviation | window summary |
| MEANGBT__min | MEANGBT | Smallest eligible value | window summary |
| MEANGBT__max | MEANGBT | Largest eligible value | window summary |
| MEANGBT__range | MEANGBT | Maximum minus minimum | window summary |
| MEANGBT__iqr | MEANGBT | 75th percentile minus 25th percentile | window summary |
| MEANGBT__slope | MEANGBT | Least-squares slope against elapsed hours | window summary |
| MEANGBT__change | MEANGBT | Last eligible value minus first eligible value | window summary |
| MEANGBT__last | MEANGBT | Last eligible value | window summary |
| MEANGBT__volatility | MEANGBT | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| MEANGBT__max_step | MEANGBT | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| MEANGBT__missing | MEANGBT | Fraction of cadence slots with no eligible measurement | window summary |
| R_VALUE__mean | R_VALUE | Arithmetic mean of eligible samples | window summary |
| R_VALUE__median | R_VALUE | 50th percentile of eligible samples | window summary |
| R_VALUE__std | R_VALUE | Population standard deviation | window summary |
| R_VALUE__min | R_VALUE | Smallest eligible value | window summary |
| R_VALUE__max | R_VALUE | Largest eligible value | window summary |
| R_VALUE__range | R_VALUE | Maximum minus minimum | window summary |
| R_VALUE__iqr | R_VALUE | 75th percentile minus 25th percentile | window summary |
| R_VALUE__slope | R_VALUE | Least-squares slope against elapsed hours | window summary |
| R_VALUE__change | R_VALUE | Last eligible value minus first eligible value | window summary |
| R_VALUE__last | R_VALUE | Last eligible value | window summary |
| R_VALUE__volatility | R_VALUE | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| R_VALUE__max_step | R_VALUE | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| R_VALUE__missing | R_VALUE | Fraction of cadence slots with no eligible measurement | window summary |
| TOTBSQ__mean | TOTBSQ | Arithmetic mean of eligible samples | window summary |
| TOTBSQ__median | TOTBSQ | 50th percentile of eligible samples | window summary |
| TOTBSQ__std | TOTBSQ | Population standard deviation | window summary |
| TOTBSQ__min | TOTBSQ | Smallest eligible value | window summary |
| TOTBSQ__max | TOTBSQ | Largest eligible value | window summary |
| TOTBSQ__range | TOTBSQ | Maximum minus minimum | window summary |
| TOTBSQ__iqr | TOTBSQ | 75th percentile minus 25th percentile | window summary |
| TOTBSQ__slope | TOTBSQ | Least-squares slope against elapsed hours | window summary |
| TOTBSQ__change | TOTBSQ | Last eligible value minus first eligible value | window summary |
| TOTBSQ__last | TOTBSQ | Last eligible value | window summary |
| TOTBSQ__volatility | TOTBSQ | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| TOTBSQ__max_step | TOTBSQ | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| TOTBSQ__missing | TOTBSQ | Fraction of cadence slots with no eligible measurement | window summary |
| ABSNJZH__mean | ABSNJZH | Arithmetic mean of eligible samples | window summary |
| ABSNJZH__median | ABSNJZH | 50th percentile of eligible samples | window summary |
| ABSNJZH__std | ABSNJZH | Population standard deviation | window summary |
| ABSNJZH__min | ABSNJZH | Smallest eligible value | window summary |
| ABSNJZH__max | ABSNJZH | Largest eligible value | window summary |
| ABSNJZH__range | ABSNJZH | Maximum minus minimum | window summary |
| ABSNJZH__iqr | ABSNJZH | 75th percentile minus 25th percentile | window summary |
| ABSNJZH__slope | ABSNJZH | Least-squares slope against elapsed hours | window summary |
| ABSNJZH__change | ABSNJZH | Last eligible value minus first eligible value | window summary |
| ABSNJZH__last | ABSNJZH | Last eligible value | window summary |
| ABSNJZH__volatility | ABSNJZH | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| ABSNJZH__max_step | ABSNJZH | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| ABSNJZH__missing | ABSNJZH | Fraction of cadence slots with no eligible measurement | window summary |
| SAVNCPP__mean | SAVNCPP | Arithmetic mean of eligible samples | window summary |
| SAVNCPP__median | SAVNCPP | 50th percentile of eligible samples | window summary |
| SAVNCPP__std | SAVNCPP | Population standard deviation | window summary |
| SAVNCPP__min | SAVNCPP | Smallest eligible value | window summary |
| SAVNCPP__max | SAVNCPP | Largest eligible value | window summary |
| SAVNCPP__range | SAVNCPP | Maximum minus minimum | window summary |
| SAVNCPP__iqr | SAVNCPP | 75th percentile minus 25th percentile | window summary |
| SAVNCPP__slope | SAVNCPP | Least-squares slope against elapsed hours | window summary |
| SAVNCPP__change | SAVNCPP | Last eligible value minus first eligible value | window summary |
| SAVNCPP__last | SAVNCPP | Last eligible value | window summary |
| SAVNCPP__volatility | SAVNCPP | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| SAVNCPP__max_step | SAVNCPP | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| SAVNCPP__missing | SAVNCPP | Fraction of cadence slots with no eligible measurement | window summary |
| TOTFZ__mean | TOTFZ | Arithmetic mean of eligible samples | window summary |
| TOTFZ__median | TOTFZ | 50th percentile of eligible samples | window summary |
| TOTFZ__std | TOTFZ | Population standard deviation | window summary |
| TOTFZ__min | TOTFZ | Smallest eligible value | window summary |
| TOTFZ__max | TOTFZ | Largest eligible value | window summary |
| TOTFZ__range | TOTFZ | Maximum minus minimum | window summary |
| TOTFZ__iqr | TOTFZ | 75th percentile minus 25th percentile | window summary |
| TOTFZ__slope | TOTFZ | Least-squares slope against elapsed hours | window summary |
| TOTFZ__change | TOTFZ | Last eligible value minus first eligible value | window summary |
| TOTFZ__last | TOTFZ | Last eligible value | window summary |
| TOTFZ__volatility | TOTFZ | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| TOTFZ__max_step | TOTFZ | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| TOTFZ__missing | TOTFZ | Fraction of cadence slots with no eligible measurement | window summary |
| MEANPOT__mean | MEANPOT | Arithmetic mean of eligible samples | window summary |
| MEANPOT__median | MEANPOT | 50th percentile of eligible samples | window summary |
| MEANPOT__std | MEANPOT | Population standard deviation | window summary |
| MEANPOT__min | MEANPOT | Smallest eligible value | window summary |
| MEANPOT__max | MEANPOT | Largest eligible value | window summary |
| MEANPOT__range | MEANPOT | Maximum minus minimum | window summary |
| MEANPOT__iqr | MEANPOT | 75th percentile minus 25th percentile | window summary |
| MEANPOT__slope | MEANPOT | Least-squares slope against elapsed hours | window summary |
| MEANPOT__change | MEANPOT | Last eligible value minus first eligible value | window summary |
| MEANPOT__last | MEANPOT | Last eligible value | window summary |
| MEANPOT__volatility | MEANPOT | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| MEANPOT__max_step | MEANPOT | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| MEANPOT__missing | MEANPOT | Fraction of cadence slots with no eligible measurement | window summary |
| EPSZ__mean | EPSZ | Arithmetic mean of eligible samples | window summary |
| EPSZ__median | EPSZ | 50th percentile of eligible samples | window summary |
| EPSZ__std | EPSZ | Population standard deviation | window summary |
| EPSZ__min | EPSZ | Smallest eligible value | window summary |
| EPSZ__max | EPSZ | Largest eligible value | window summary |
| EPSZ__range | EPSZ | Maximum minus minimum | window summary |
| EPSZ__iqr | EPSZ | 75th percentile minus 25th percentile | window summary |
| EPSZ__slope | EPSZ | Least-squares slope against elapsed hours | window summary |
| EPSZ__change | EPSZ | Last eligible value minus first eligible value | window summary |
| EPSZ__last | EPSZ | Last eligible value | window summary |
| EPSZ__volatility | EPSZ | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| EPSZ__max_step | EPSZ | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| EPSZ__missing | EPSZ | Fraction of cadence slots with no eligible measurement | window summary |
| SHRGT45__mean | SHRGT45 | Arithmetic mean of eligible samples | window summary |
| SHRGT45__median | SHRGT45 | 50th percentile of eligible samples | window summary |
| SHRGT45__std | SHRGT45 | Population standard deviation | window summary |
| SHRGT45__min | SHRGT45 | Smallest eligible value | window summary |
| SHRGT45__max | SHRGT45 | Largest eligible value | window summary |
| SHRGT45__range | SHRGT45 | Maximum minus minimum | window summary |
| SHRGT45__iqr | SHRGT45 | 75th percentile minus 25th percentile | window summary |
| SHRGT45__slope | SHRGT45 | Least-squares slope against elapsed hours | window summary |
| SHRGT45__change | SHRGT45 | Last eligible value minus first eligible value | window summary |
| SHRGT45__last | SHRGT45 | Last eligible value | window summary |
| SHRGT45__volatility | SHRGT45 | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| SHRGT45__max_step | SHRGT45 | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| SHRGT45__missing | SHRGT45 | Fraction of cadence slots with no eligible measurement | window summary |
| MEANGBZ__mean | MEANGBZ | Arithmetic mean of eligible samples | window summary |
| MEANGBZ__median | MEANGBZ | 50th percentile of eligible samples | window summary |
| MEANGBZ__std | MEANGBZ | Population standard deviation | window summary |
| MEANGBZ__min | MEANGBZ | Smallest eligible value | window summary |
| MEANGBZ__max | MEANGBZ | Largest eligible value | window summary |
| MEANGBZ__range | MEANGBZ | Maximum minus minimum | window summary |
| MEANGBZ__iqr | MEANGBZ | 75th percentile minus 25th percentile | window summary |
| MEANGBZ__slope | MEANGBZ | Least-squares slope against elapsed hours | window summary |
| MEANGBZ__change | MEANGBZ | Last eligible value minus first eligible value | window summary |
| MEANGBZ__last | MEANGBZ | Last eligible value | window summary |
| MEANGBZ__volatility | MEANGBZ | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| MEANGBZ__max_step | MEANGBZ | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| MEANGBZ__missing | MEANGBZ | Fraction of cadence slots with no eligible measurement | window summary |
| MEANGBH__mean | MEANGBH | Arithmetic mean of eligible samples | window summary |
| MEANGBH__median | MEANGBH | 50th percentile of eligible samples | window summary |
| MEANGBH__std | MEANGBH | Population standard deviation | window summary |
| MEANGBH__min | MEANGBH | Smallest eligible value | window summary |
| MEANGBH__max | MEANGBH | Largest eligible value | window summary |
| MEANGBH__range | MEANGBH | Maximum minus minimum | window summary |
| MEANGBH__iqr | MEANGBH | 75th percentile minus 25th percentile | window summary |
| MEANGBH__slope | MEANGBH | Least-squares slope against elapsed hours | window summary |
| MEANGBH__change | MEANGBH | Last eligible value minus first eligible value | window summary |
| MEANGBH__last | MEANGBH | Last eligible value | window summary |
| MEANGBH__volatility | MEANGBH | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| MEANGBH__max_step | MEANGBH | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| MEANGBH__missing | MEANGBH | Fraction of cadence slots with no eligible measurement | window summary |
| MEANJZH__mean | MEANJZH | Arithmetic mean of eligible samples | window summary |
| MEANJZH__median | MEANJZH | 50th percentile of eligible samples | window summary |
| MEANJZH__std | MEANJZH | Population standard deviation | window summary |
| MEANJZH__min | MEANJZH | Smallest eligible value | window summary |
| MEANJZH__max | MEANJZH | Largest eligible value | window summary |
| MEANJZH__range | MEANJZH | Maximum minus minimum | window summary |
| MEANJZH__iqr | MEANJZH | 75th percentile minus 25th percentile | window summary |
| MEANJZH__slope | MEANJZH | Least-squares slope against elapsed hours | window summary |
| MEANJZH__change | MEANJZH | Last eligible value minus first eligible value | window summary |
| MEANJZH__last | MEANJZH | Last eligible value | window summary |
| MEANJZH__volatility | MEANJZH | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| MEANJZH__max_step | MEANJZH | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| MEANJZH__missing | MEANJZH | Fraction of cadence slots with no eligible measurement | window summary |
| TOTFY__mean | TOTFY | Arithmetic mean of eligible samples | window summary |
| TOTFY__median | TOTFY | 50th percentile of eligible samples | window summary |
| TOTFY__std | TOTFY | Population standard deviation | window summary |
| TOTFY__min | TOTFY | Smallest eligible value | window summary |
| TOTFY__max | TOTFY | Largest eligible value | window summary |
| TOTFY__range | TOTFY | Maximum minus minimum | window summary |
| TOTFY__iqr | TOTFY | 75th percentile minus 25th percentile | window summary |
| TOTFY__slope | TOTFY | Least-squares slope against elapsed hours | window summary |
| TOTFY__change | TOTFY | Last eligible value minus first eligible value | window summary |
| TOTFY__last | TOTFY | Last eligible value | window summary |
| TOTFY__volatility | TOTFY | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| TOTFY__max_step | TOTFY | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| TOTFY__missing | TOTFY | Fraction of cadence slots with no eligible measurement | window summary |
| MEANJZD__mean | MEANJZD | Arithmetic mean of eligible samples | window summary |
| MEANJZD__median | MEANJZD | 50th percentile of eligible samples | window summary |
| MEANJZD__std | MEANJZD | Population standard deviation | window summary |
| MEANJZD__min | MEANJZD | Smallest eligible value | window summary |
| MEANJZD__max | MEANJZD | Largest eligible value | window summary |
| MEANJZD__range | MEANJZD | Maximum minus minimum | window summary |
| MEANJZD__iqr | MEANJZD | 75th percentile minus 25th percentile | window summary |
| MEANJZD__slope | MEANJZD | Least-squares slope against elapsed hours | window summary |
| MEANJZD__change | MEANJZD | Last eligible value minus first eligible value | window summary |
| MEANJZD__last | MEANJZD | Last eligible value | window summary |
| MEANJZD__volatility | MEANJZD | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| MEANJZD__max_step | MEANJZD | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| MEANJZD__missing | MEANJZD | Fraction of cadence slots with no eligible measurement | window summary |
| MEANALP__mean | MEANALP | Arithmetic mean of eligible samples | window summary |
| MEANALP__median | MEANALP | 50th percentile of eligible samples | window summary |
| MEANALP__std | MEANALP | Population standard deviation | window summary |
| MEANALP__min | MEANALP | Smallest eligible value | window summary |
| MEANALP__max | MEANALP | Largest eligible value | window summary |
| MEANALP__range | MEANALP | Maximum minus minimum | window summary |
| MEANALP__iqr | MEANALP | 75th percentile minus 25th percentile | window summary |
| MEANALP__slope | MEANALP | Least-squares slope against elapsed hours | window summary |
| MEANALP__change | MEANALP | Last eligible value minus first eligible value | window summary |
| MEANALP__last | MEANALP | Last eligible value | window summary |
| MEANALP__volatility | MEANALP | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| MEANALP__max_step | MEANALP | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| MEANALP__missing | MEANALP | Fraction of cadence slots with no eligible measurement | window summary |
| TOTFX__mean | TOTFX | Arithmetic mean of eligible samples | window summary |
| TOTFX__median | TOTFX | 50th percentile of eligible samples | window summary |
| TOTFX__std | TOTFX | Population standard deviation | window summary |
| TOTFX__min | TOTFX | Smallest eligible value | window summary |
| TOTFX__max | TOTFX | Largest eligible value | window summary |
| TOTFX__range | TOTFX | Maximum minus minimum | window summary |
| TOTFX__iqr | TOTFX | 75th percentile minus 25th percentile | window summary |
| TOTFX__slope | TOTFX | Least-squares slope against elapsed hours | window summary |
| TOTFX__change | TOTFX | Last eligible value minus first eligible value | window summary |
| TOTFX__last | TOTFX | Last eligible value | window summary |
| TOTFX__volatility | TOTFX | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| TOTFX__max_step | TOTFX | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| TOTFX__missing | TOTFX | Fraction of cadence slots with no eligible measurement | window summary |
| EPSY__mean | EPSY | Arithmetic mean of eligible samples | window summary |
| EPSY__median | EPSY | 50th percentile of eligible samples | window summary |
| EPSY__std | EPSY | Population standard deviation | window summary |
| EPSY__min | EPSY | Smallest eligible value | window summary |
| EPSY__max | EPSY | Largest eligible value | window summary |
| EPSY__range | EPSY | Maximum minus minimum | window summary |
| EPSY__iqr | EPSY | 75th percentile minus 25th percentile | window summary |
| EPSY__slope | EPSY | Least-squares slope against elapsed hours | window summary |
| EPSY__change | EPSY | Last eligible value minus first eligible value | window summary |
| EPSY__last | EPSY | Last eligible value | window summary |
| EPSY__volatility | EPSY | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| EPSY__max_step | EPSY | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| EPSY__missing | EPSY | Fraction of cadence slots with no eligible measurement | window summary |
| EPSX__mean | EPSX | Arithmetic mean of eligible samples | window summary |
| EPSX__median | EPSX | 50th percentile of eligible samples | window summary |
| EPSX__std | EPSX | Population standard deviation | window summary |
| EPSX__min | EPSX | Smallest eligible value | window summary |
| EPSX__max | EPSX | Largest eligible value | window summary |
| EPSX__range | EPSX | Maximum minus minimum | window summary |
| EPSX__iqr | EPSX | 75th percentile minus 25th percentile | window summary |
| EPSX__slope | EPSX | Least-squares slope against elapsed hours | window summary |
| EPSX__change | EPSX | Last eligible value minus first eligible value | window summary |
| EPSX__last | EPSX | Last eligible value | window summary |
| EPSX__volatility | EPSX | Mean absolute difference across adjacent eligible cadence pairs | window summary |
| EPSX__max_step | EPSX | Largest absolute difference across adjacent eligible cadence pairs | window summary |
| EPSX__missing | EPSX | Fraction of cadence slots with no eligible measurement | window summary |
| window__missing_rate | window | Window quality or heliocentric geometry summary | window summary |
| window__quality_nonzero_rate | window | Window quality or heliocentric geometry summary | window summary |
| HC_ANGLE__mean | HC_ANGLE | Window quality or heliocentric geometry summary | window summary |
| HC_ANGLE__max | HC_ANGLE | Window quality or heliocentric geometry summary | window summary |
| USFLUX__segment0 | USFLUX | Median in the indicated ordered 3-hour segment | sequential state input |
| USFLUX__segment1 | USFLUX | Median in the indicated ordered 3-hour segment | sequential state input |
| USFLUX__segment2 | USFLUX | Median in the indicated ordered 3-hour segment | sequential state input |
| USFLUX__segment3 | USFLUX | Median in the indicated ordered 3-hour segment | sequential state input |
| MEANSHR__segment0 | MEANSHR | Median in the indicated ordered 3-hour segment | sequential state input |
| MEANSHR__segment1 | MEANSHR | Median in the indicated ordered 3-hour segment | sequential state input |
| MEANSHR__segment2 | MEANSHR | Median in the indicated ordered 3-hour segment | sequential state input |
| MEANSHR__segment3 | MEANSHR | Median in the indicated ordered 3-hour segment | sequential state input |
| TOTUSJH__segment0 | TOTUSJH | Median in the indicated ordered 3-hour segment | sequential state input |
| TOTUSJH__segment1 | TOTUSJH | Median in the indicated ordered 3-hour segment | sequential state input |
| TOTUSJH__segment2 | TOTUSJH | Median in the indicated ordered 3-hour segment | sequential state input |
| TOTUSJH__segment3 | TOTUSJH | Median in the indicated ordered 3-hour segment | sequential state input |
| R_VALUE__segment0 | R_VALUE | Median in the indicated ordered 3-hour segment | sequential state input |
| R_VALUE__segment1 | R_VALUE | Median in the indicated ordered 3-hour segment | sequential state input |
| R_VALUE__segment2 | R_VALUE | Median in the indicated ordered 3-hour segment | sequential state input |
| R_VALUE__segment3 | R_VALUE | Median in the indicated ordered 3-hour segment | sequential state input |
