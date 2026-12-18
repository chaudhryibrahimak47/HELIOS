# Leakage validation

Each issue time is the observation start plus 12 hours. Measurements use a 12-minute grid in
[start, issue), and the forecast covers [issue, issue + 24 hours). SWAN-SF labels each window by its
strongest associated flare in the forecast interval. [SWAN-SF dataset record](https://doi.org/10.7910/DVN/EBCFKM)
· [Benchmark time slicing](https://doi.org/10.3847/1538-4365/abec88)

The five original partitions are ordered by their first observation date. Raw dates overlap at adjacent
boundaries, so earlier windows are purged when their forecast ends after the earliest original later
observation. Half-open intervals permit end-to-start equality. The audit found zero retained observation
crossings, forecast crossings, shared HARPs and shared archived event IDs across all ten pairs.

| earlier | later | raw_observation_crossings | raw_horizon_crossings | observation_crossings | horizon_crossings | shared_harps | shared_event_ids | clearance_hours |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | 675 | 865 | 0 | 0 | 0 | 0 | 0 |
| 1 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 1.426e+04 |
| 1 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 1.972e+04 |
| 1 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 2.639e+04 |
| 2 | 3 | 768 | 768 | 0 | 0 | 0 | 0 | 1.8 |
| 2 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 5470 |
| 2 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 1.213e+04 |
| 3 | 4 | 846 | 1019 | 0 | 0 | 0 | 0 | 0 |
| 3 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 6663 |
| 4 | 5 | 524 | 529 | 0 | 0 | 0 | 0 | 2.8 |

| partition | windows | eligible | retained | positive | retained_positive |
| --- | --- | --- | --- | --- | --- |
| 1 | 73492 | 73492 | 72627 | 1254 | 1162 |
| 2 | 88557 | 88557 | 87789 | 1401 | 1268 |
| 3 | 42510 | 42510 | 41491 | 1424 | 1322 |
| 4 | 51261 | 51261 | 50732 | 1165 | 1076 |
| 5 | 75365 | 75365 | 75365 | 990 | 990 |

| Stage | Fitting scope | Later use |
| --- | --- | --- |
| Rules, sequences and discretization | Partition 1 magnetic data and discovery outcomes | Freeze before classifier fitting. Recheck rule metrics in partition 4. |
| Regimes and novelty | Partition 1 magnetic sample without outcome inputs | Frozen inference on subsequent windows. Outcome used for descriptive profiles. |
| Feature selection and PCA | Partition 2, including statistical relevance | Partition 3 ranks candidate subsets before final fitting. |
| Final preprocessing and classifier fitting | Partitions 2–3 or documented subsets | Saved medians, scaler means, scaler variances and fit counts were independently reproduced. |
| Model selection and thresholds | Class weighting and resampling use training rows | Partition 4 AP ranks models and weights. Partition 4 TSS sets discrimination thresholds. |
| Held-out comparison | No fit operation in partition 5 | All 14 models scored the same 75,365 final IDs. |

Predictor allowlists exclude target classes, future flare magnitude, identifiers, archived filenames,
and catalog data. Replay packs only pre-issue magnetic traces and prediction diagnostics.
The browser requests the recorded label separately. Windows inside each cohort can still
share measurements and flare outcomes. The paired interval groups by HARP.
