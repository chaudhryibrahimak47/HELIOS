import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from src.common import RESULTS, ROOT

PAGES = {
    "data": "Data Observatory",
    "features": "Feature Intelligence",
    "regimes": "Magnetic Regime Explorer",
    "patterns": "Pattern Discovery",
    "prediction": "Flare Prediction",
    "research": "Research Findings",
}


def by_label(elements, label):
    return next(element for element in elements if element.label == label)


class MissingArtifactTests(unittest.TestCase):
    def test_empty_state(self):
        with patch("views.shared.RESULTS", RESULTS / "missing_fixture"):
            app = AppTest.from_file(ROOT / "app.py", default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertIn("Artifact unavailable", app.info[0].value)


@unittest.skipUnless((RESULTS / "tables" / "data_dictionary.csv").exists(),
                     "Run the offline pipeline to enable seven-page integration tests")
class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(ROOT / "app.py", default_timeout=45).run()
        self.assertFalse(self.app.exception)

    def open_page(self, name):
        self.app.switch_page(f"views/{name}.py").run()
        self.assertFalse(self.app.exception, [e.message for e in self.app.exception])
        self.assertEqual(self.app.title[0].value, PAGES[name])
        return self.app

    def test_startup_and_all_routes(self):
        markup = "".join(item.proto.body for item in self.app.get("html"))
        self.assertIn('id="helios-mission">Mission Control', markup)
        self.assertIn("331,185", markup)
        self.assertIn("Solar illustration", markup)
        self.assertGreaterEqual(len(self.app.get("plotly_chart")), 2)
        for view in PAGES:
            with self.subTest(page=view):
                app = self.open_page(view)
                if view != "research":
                    self.assertTrue(app.get("plotly_chart"), f"No charts generated for {view}")

    def test_data_filters_and_density_clusters(self):
        app = self.open_page("data")
        by_label(app.selectbox, "Partition").select(5).run()
        by_label(app.multiselect, "Flare label").set_value(["X"]).run()
        self.assertFalse(app.exception)
        self.assertEqual(by_label(app.metric, "Matching windows").value, "19")
        app = self.open_page("regimes")
        by_label(app.selectbox, "Clustering algorithm").select("HDBSCAN").run()
        self.assertFalse(app.exception)
        clusters = pd.read_csv(RESULTS / "clusters" / "comparison.csv").set_index("algorithm")
        self.assertEqual(by_label(app.metric, "Discovered clusters").value,
                         str(clusters.loc["HDBSCAN", "clusters"]))
        by_label(app.selectbox, "Clustering algorithm").select("Hierarchical").run()
        self.assertFalse(app.exception)
        self.assertTrue(app.get("plotly_chart"))

    def test_rule_display_filters(self):
        app = self.open_page("patterns")
        by_label(app.selectbox, "Association miner").select("FP-Growth").run()
        by_label(app.slider, "Minimum support").set_value(.25).run()
        self.assertFalse(app.exception)
        self.assertTrue(any("No rules match" in message.value for message in app.info))

    def test_prediction_curves_and_scoped_reveal(self):
        app = self.open_page("prediction")
        by_label(app.selectbox, "Curve").select("Threshold versus TSS").run()
        self.assertFalse(app.exception)
        by_label(app.selectbox, "Evaluation partition").select("Test").run()
        self.assertFalse(app.exception)
        self.assertNotIn("Threshold versus TSS", by_label(app.selectbox, "Curve").options)
        self.assertIn("Calibration reliability", by_label(app.selectbox, "Curve").options)
        app.session_state["prediction-tab"] = "Historical prediction"
        app.run()
        self.assertFalse(any("Recorded label" in item.value for item in app.info))
        self.assertNotIn("Reveal what happened", [b.label for b in app.button])
        by_label(app.button, "Reveal the model’s call").click().run()
        self.assertFalse(any("Recorded label" in item.value for item in app.info))
        by_label(app.button, "Reveal what happened").click().run()
        self.assertTrue(any("Recorded label" in item.value for item in app.info))
        by_label(app.selectbox, "Forecast issue time (UTC)").select(1).run()
        self.assertFalse(app.exception)
        self.assertNotIn("Reveal what happened", [b.label for b in app.button])
        self.assertFalse(any("Recorded label" in item.value for item in app.info))

    def test_empty_cohort_and_reset(self):
        app = self.open_page("data")
        by_label(app.multiselect, "Flare label").set_value(["X"]).run()
        self.assertTrue(any("Only M/X" in msg.value for msg in app.info))
        by_label(app.selectbox, "Active region (HARP)").select_index(1).run()
        self.assertTrue(any("No windows match" in msg.value for msg in app.info))
        by_label(app.button, "Reset filters and window").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(by_label(app.multiselect, "Flare label").value, [])

    def test_rule_identity_after_filter_and_chart_selection(self):
        import json
        app = self.open_page("patterns")
        by_label(app.slider, "Minimum confidence").set_value(.15).run()
        selector = by_label(app.selectbox, "Inspect rule")
        identity = selector.options[1]
        selector.select(identity).run()
        self.assertFalse(app.exception)
        spec = json.loads(app.get("plotly_chart")[0].proto.spec)
        data = spec["data"][0]
        self.assertEqual(data["customdata"][data["marker"]["line"]["width"].index(3)][0], identity)
        by_label(app.slider, "Minimum confidence").set_value(.1).run()
        self.assertEqual(by_label(app.selectbox, "Inspect rule").value, identity)

    def test_change_model_hides_call_and_outcome(self):
        import json
        app = self.open_page("prediction")
        app.session_state["prediction-tab"] = "Historical prediction"
        app.run()
        spec = json.loads(app.get("plotly_chart")[0].proto.spec)
        issue = pd.Timestamp(by_label(app.selectbox, "Forecast issue time (UTC)").options[0])
        for line in spec["data"]:
            self.assertLess(pd.to_datetime(line["x"]).max(), issue)
            self.assertNotIn("customdata", line)
        by_label(app.button, "Reveal the model’s call").click().run()
        by_label(app.button, "Reveal what happened").click().run()
        by_label(app.selectbox, "Frozen model").select_index(1).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["stage"], 0)
        self.assertFalse(any("Recorded label" in msg.value for msg in app.info))

    def test_test_threshold_switch(self):
        app = self.open_page("prediction")
        by_label(app.radio, "Threshold policy").set_value("HSS").run()
        self.assertTrue(any("aggregate metrics" in msg.value for msg in app.info))
        by_label(app.selectbox, "Evaluation partition").select("Test").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("false alerts" in msg.value for msg in app.markdown))


class EvidenceTests(unittest.TestCase):
    def test_baseline_includes_noise_and_weights_populations(self):
        from views.shared import weighted_rate
        profiles = pd.read_csv(RESULTS / "clusters/profiles.csv")
        for _, rows in profiles.groupby("algorithm"):
            self.assertAlmostEqual(weighted_rate(rows.population, rows.flare_prevalence), 164/6527)

    def test_point_callback_validates_identity(self):
        from views.shared import select_point
        state = {"plot": {"selection": {"points": [{"customdata": ["rule B"]}]}}}
        with patch("views.shared.st.session_state", state):
            select_point("plot", "choice", ["rule A"])
            self.assertNotIn("choice", state)
            select_point("plot", "choice", ["rule A", "rule B"])
            self.assertEqual(state["choice"], "rule B")

    def test_alert_counts_match_saved_thresholds(self):
        import numpy as np
        from views.prediction import counts
        scores = pd.read_parquet(RESULTS / "predictions/test_scores.parquet")
        cases = pd.read_parquet(RESULTS / "predictions/test_context.parquet", columns=["window_id", "target"])
        metrics = pd.read_csv(RESULTS / "metrics/classification.csv")
        for _, row in metrics.iterrows():
            if row.split == "Validation":
                self.assertIsNone(counts(row, "HSS"))
                continue
            merged = cases.merge(scores[scores.model == row.model], on="window_id")
            for policy, threshold in [("TSS", row.threshold), ("HSS", row.hss_threshold)]:
                actual = counts(row, policy)
                raised = merged.score >= threshold
                positives = merged.target.astype(bool)
                self.assertEqual(actual.sum(), len(merged))
                self.assertEqual(actual[1, 1], np.sum(raised & positives), row.model)
                self.assertEqual(actual[0, 1], np.sum(raised & ~positives), row.model)
