# HELIOS user guide

Run `streamlit run app.py` from the project folder and open [Mission Control](http://localhost:8501).

| Page | What to do |
| --- | --- |
| Mission Control | Check benchmark coverage, labeled-window prevalence and the measured difference between conventional and integrated prediction. Switch among historical activity, partition cohorts and magnetic evolution. |
| Data Observatory | Select partition, dates, flare labels and HARP. Inspect distributions, individual traces and data quality. Export filtered windows or the dictionary. |
| Feature Intelligence | Inspect feature-selection methods, internal validation, statistical evidence and the PCA projection. |
| Magnetic Regime Explorer | Change clustering method to inspect profiles, silhouette and coverage. Switch to anomaly detection for validation-window Isolation Forest or LOF scores. |
| Pattern Discovery | Filter saved rules by consequent, support, confidence and lift. Select a signature to compare discovery and validation metrics. |
| Flare Prediction | Compare validation and test metrics. Select a frozen model, HARP and issue time to score a historical window. |
| Solar Event Replay | Browse any held-out HARP or pick a neutral case from the example list. Use Play, Pause, Reset, speed, the issue-time selector, or the slider. Amber shading marks observed history and blue shading marks the forecast interval. Reveal the outcome for the current issue to show its recorded label and verified linked GOES peak where available. Moving to another issue hides that information. |
| Explainable AI | Browse global TreeSHAP rankings and dependence plots. Use the local view to inspect contributors to a case's model margin. |
| Research Findings and About | Read the measured findings, scientific protocol, syllabus matrix, leakage audit and references. |

The prediction page shows an uncalibrated model score or SVM decision margin. The discrimination threshold was chosen on validation data. Flare Prediction recomputes individual forecasts from saved historical inputs and the frozen pipeline. Replay reads stored predictions for client-side playback and requests recorded outcomes only when you reveal them.

For missing generated artifacts, run `python scripts/run_pipeline.py`. The app displays the missing filename. Restart the app after replacing a complete experiment to ensure the displayed runs are aligned.
