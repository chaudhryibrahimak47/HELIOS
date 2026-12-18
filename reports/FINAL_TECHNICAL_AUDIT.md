# HELIOS final technical audit

The audit checked the code, source archive checksums, local partition artifacts, study boundaries,
frozen inference, output tables, and nine-page interface. The seven archives matched their reference MD5
values. Predictor fingerprints matched before and after verification. This revision did not rerun dataset
ingestion or fit replacement predictive models. Six auxiliary K-Means fits measure cluster stability.

## Verified dataset

- **331,185** original labeled windows, **19,871,100** individual magnetic
  measurement rows, and **3,205** unique HARP identifiers.
- **6,234** M/X-labeled windows (**1.88%**), associated with
  **431** distinct catalog-verified M/X events. Matching checks flare class and peak
  timestamp inside the forecast horizon.
- **331,185** quality-eligible windows. **328,004** remain after
  temporal purging across discovery, training, validation and test roles.
- Coverage is **2010-05-01 00:00:00** to **2018-08-17 05:36:00 UTC**. The original benchmark uses
  12-hour observations at 12-minute cadence
  and a 24-hour forecast horizon.

| partition | first | last | regions | windows | class_FQ | class_B | class_C | class_M | class_X | missing_raw_tokens | masked_magnetic_values | retained |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2010-05-01 00:00:00 | 2012-03-13 06:12:00 | 700 | 73492 | 60130 | 5692 | 6416 | 1089 | 165 | 35535865 | 4904624 | 72627 |
| 2 | 2012-03-02 23:36:00 | 2013-10-28 15:36:00 | 885 | 88557 | 73368 | 4978 | 8810 | 1329 | 72 | 44495707 | 7247811 | 87789 |
| 3 | 2013-10-17 22:48:00 | 2014-06-14 12:12:00 | 390 | 42510 | 34762 | 685 | 5639 | 1288 | 136 | 20710712 | 2925261 | 41491 |
| 4 | 2014-06-02 19:24:00 | 2015-03-18 15:12:00 | 472 | 51261 | 43294 | 846 | 5956 | 1012 | 153 | 25139507 | 3469707 | 50732 |
| 5 | 2015-03-07 10:00:00 | 2018-08-17 05:36:00 | 758 | 75365 | 62688 | 5924 | 5763 | 971 | 19 | 36768342 | 4791998 | 75365 |

Raw missing tokens include optional flare-history text. The masked magnetic cell count covers the eight
selected magnetic series after quality handling. Counts concern the archive's HARP patches and selected
forecast windows. [SWAN-SF documentation](https://doi.org/10.1038/s41597-020-0548-x)

## Issues and corrections

| description | severity | supporting_evidence | corrective_action | verification_outcome | remaining_limitations |
| --- | --- | --- | --- | --- | --- |
| Replay preset labels disclosed the outcome before reveal. | High | The prior picker named true and false positive and negative categories. | Use neutral case labels and fetch the recorded outcome on demand. | Browser reveal is scoped to the selected issue and the next issue hides the outcome. | Retrospective outcome categories remain available in Explainable AI. |
| Prediction reveal could persist across windows. | Medium | The prior prediction widget reused one reveal key for every model and window. | Scope the reveal key to the frozen model and selected window. | Newly selected windows begin with their outcome hidden. | One outcome can be revealed per historical forecast. |
| Replay slider caused per-window Python reruns. | Medium | The old slider loaded individual traces and recomputed pattern and novelty diagnostics. | Load one HARP timeline with saved predictions and advance in the browser. | Play pause reset speed and scrubbing use the local player. A reveal makes a separate server request. | Changing HARP or plotted variables reloads the scoped timeline. |
| Visual presentation lacked a distinct identity. | Medium | Original cream logo panels and generic metrics lacked an animated solar hero. | Add a transparent dark wordmark and a labeled solar illustration with animated glow and paths. | The original PNG is preserved. Hero graphic cards and logo render in the browser. | The Sun graphic is an illustration. |
| Raw windows and physical events needed separate counts. | Medium | Overlapping windows can reference the same event and temporal boundaries remove rows. | Reconcile raw quality-eligible and retained cohorts and link event IDs with matching magnitudes and peak intervals. | Confirmed 6234 major windows linked to 431 distinct class-and-interval verified catalog events. | The counts apply to the supplied benchmark. |
| Flare-class plot left its log scale implicit. | Low | The previous plot set log_y without identifying the scale. | Label the logarithmic axis and use stable flare-class colors. | Mission Control shows prevalence separately on a linear percentage axis. | Rare classes remain resolved at lower counts. |
| Inactive tab content was loaded eagerly. | Medium | The original tab panels rendered all charts and lookups on every visit. | Use tracked tabs and cached scoped artifact readers. | Unselected analysis panels skip their charts and trace queries. | A deliberate tab change triggers one rerun. |
| K-Means stability was unmeasured. | Medium | Only within-sample silhouette and the elbow were reported. | Run six seeded 80%-HARP samples against the saved assignment. | Median adjusted Rand 0.961 and minimum 0.744 with the saved fit unchanged. | The stability probe fixes discovery scaling and covers one discovery partition. |
| Imputation quality could not be distinguished. | Low | The selected validation summary columns had zero missing inputs before imputation. | Document the evidence limitation and keep the executed preprocessing comparison. | Mean median and KNN variants all ran and the standard-scaled variants tied. | Imputation quality under missingness remains unmeasured. |
| An old server process retained a stale shared view module during live verification. | Low | A page reload showed an import error after the asset helper changed. | Restart the owned Streamlit process before smoke testing the final revision. | The clean process returned healthy status and served all nine routes. | Restart after replacing Python modules if Streamlit hot reload does not pick up all imports. |

## Reproduction and evidence

- [Syllabus compliance](SYLLABUS_COMPLIANCE.md)
- [Leakage validation](LEAKAGE_VALIDATION.md)
- [Experiment verification](EXPERIMENT_VERIFICATION.md)
- [Implementation audit CSV](../results/tables/implementation_audit.csv)
- [Independent verification log](../logs/final-verification.log)
- [Automated test log](../logs/revision-tests.log)
- [Desktop Mission Control](../results/screenshots/mission-control.jpg), [mobile Mission Control](../results/screenshots/mission-mobile.jpg), and [Solar Event Replay](../results/screenshots/solar-event-replay.jpg)

Run **python scripts/verify_project.py --hash-archives** to repeat the artifact verification and
**python scripts/write_final_audit.py** to regenerate these reports.
