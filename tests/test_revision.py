import json
import unittest

import joblib
import pandas as pd
from threadpoolctl import threadpool_limits

from src.common import DATA, MODELS, RESULTS
from src.patterns import RULE_PATH
from src.prediction import ABLATION, input_frame, load_artifact, predict_historical
from src.regimes import REGIME_PATH
from src.verification import digests

EVIDENCE = DATA / "metadata" / "final_verification.json"


@unittest.skipUnless(EVIDENCE.exists(), "Generate the final audit artifacts first")
class ArtifactVerificationTests(unittest.TestCase):
    def test_cross_split_verification_and_event_denominator(self):
        boundaries = pd.read_csv(RESULTS / "tables/verified_boundaries.csv")
        self.assertEqual(len(boundaries), 10)
        self.assertTrue(boundaries[["observation_crossings", "horizon_crossings",
                                    "shared_harps", "shared_event_ids"]].eq(0).all().all())
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))["dataset"]
        self.assertEqual(evidence["verified_major_windows"], evidence["major_windows"])
        self.assertLess(evidence["verified_major_events"], evidence["major_windows"])

    def test_frozen_model_bytes_match_audit(self):
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        files = [*MODELS.glob("*.joblib"), MODELS / "registry.json"]
        self.assertEqual(digests(files), evidence["frozen_model_sha256"])

    def test_prediction_is_invariant_to_label_and_identifier_changes(self):
        configs = json.loads((MODELS / "registry.json").read_text(encoding="utf-8"))["models"]
        raw = pd.read_parquet(DATA / "processed" / "windows_5.parquet",
                              filters=[("window_id", "==", 5000932)])
        altered = raw.assign(harp=-1, target=1 - raw.target, magnitude="X99.9", event_id=99999999)
        patterns, regimes = joblib.load(RULE_PATH), joblib.load(REGIME_PATH)
        artifact = load_artifact(configs[ABLATION[-1]])
        with threadpool_limits(limits=4):
            valid = input_frame(raw, artifact["selected"], patterns, regimes)
            simulated = input_frame(altered, artifact["selected"], patterns, regimes)
            pd.testing.assert_frame_equal(valid, simulated)
            one, first = predict_historical(raw, artifact, patterns, regimes)
            two, second = predict_historical(altered, artifact, patterns, regimes)
        self.assertEqual(one.item(), two.item())
        self.assertEqual(first.item(), second.item())
