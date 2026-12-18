import gzip
import io
import json
import tarfile
import tempfile
import unittest

import numpy as np
import pandas as pd
import pyarrow as pa
from threadpoolctl import threadpool_limits

from src.common import DATA, RESULTS
from src.features import FEATURES, PARAMETERS, STATES, window_features
from src.ingestion import COLUMNS, archive_stream, consume_batch, valid_member, window_metadata
from src.patterns import (RULE_PATH, apriori, contains_sequence, fit_tail_cuts, fp_growth,
                          prefixspan, rule_metrics)
from src.prediction import (ABLATION, REGISTRY, evaluate, hss_from_counts, input_frame, load_artifact,
                            predict_historical, validation_hss_threshold, validation_threshold)
from src.protocol import assert_clean, bounded, purge_pair
from src.regimes import REGIME_PATH
from src.transforms import SkewAwareScaler


class IngestionTests(unittest.TestCase):
    def test_archive_stream_and_path_handling(self):
        with tempfile.TemporaryDirectory() as folder:
            from pathlib import Path
            source = Path(folder) / "fixture.tar.gz"
            with tarfile.open(source, "w:gz") as archive:
                member = tarfile.TarInfo("valid.csv")
                content = b"test\n"
                member.size = len(content)
                archive.addfile(member, io.BytesIO(content))
            with archive_stream(source) as (archive, hashes):
                member = archive.next()
                self.assertEqual(valid_member(member), "valid.csv")
                self.assertEqual(archive.extractfile(member).read(), content)
            self.assertEqual(len(hashes.sha256.hexdigest()), 64)
            self.assertEqual(gzip.decompress(source.read_bytes())[:9], b"valid.csv")
            with self.assertRaises(ValueError):
                valid_member(tarfile.TarInfo("../escape.csv"))

    def test_benchmark_label_and_cadence(self):
        name = "partition1/FL/M1.0@701:Primary_ar6_s2011-01-01T00:00:00_e2011-01-01T11:48:00.csv"
        window = window_metadata(name, 1, 1)
        self.assertEqual(window["target"], 1)
        self.assertEqual(window["issue"] - window["start"], pd.Timedelta(hours=12))
        self.assertEqual(window["prediction_end"] - window["issue"], pd.Timedelta(hours=24))
        with self.assertRaises(ValueError):
            window_metadata(name.replace("/FL/", "/NF/"), 1, 1)
        with self.assertRaises(ValueError):
            window_metadata(name.replace("11:48:00", "12:00:00"), 1, 1)

    def test_schema_quality_and_window_deduplication(self):
        from collections import Counter

        name = "partition1/NF/FQ_ar6_s2011-01-01T00:00:00_e2011-01-01T11:48:00.csv"
        metadata = pd.DataFrame([window_metadata(name, 1, 1)])

        def row(time, magnetic, trusted):
            payload = {c: "0" for c in COLUMNS}
            payload.update({p: magnetic for p in PARAMETERS})
            payload.update(Timestamp=f"2011-01-01 {time}", IS_TMFI=trusted, SPEI="True")
            return ("\t".join(payload[c] for c in COLUMNS) + "\n").encode()

        body = row("00:00:00", "2", "True") + row("00:12:00", "1e9", "False")
        body += row("00:00:00", "9", "True") + row("00:24:00", "broken", "True")
        audit = Counter()
        frame, trace, keys = consume_batch(metadata, [body], [4], audit)
        self.assertEqual(frame["USFLUX__mean"].item(), 2.)
        self.assertAlmostEqual(frame["USFLUX__missing"].item(), 59 / 60)
        self.assertEqual(audit["duplicate_within_window"], 1)
        self.assertEqual(audit["invalid:USFLUX"], 1)
        self.assertFalse(frame.eligible_quality.item())
        self.assertEqual(trace.num_rows, 3)
        self.assertEqual(len(keys), 4)
        with self.assertRaises(pa.ArrowInvalid):
            consume_batch(metadata, [b"2011-01-01 00:00:00\t5\n"], [1], Counter())

    def test_window_statistics_preserve_time_gaps(self):
        x = np.tile(np.arange(60, dtype=float)[None, :, None], (1, 1, len(PARAMETERS)))
        x[0, 10:20, 0] = np.nan
        features, states = window_features(x)
        computed = dict(zip(FEATURES, features[0]))
        self.assertAlmostEqual(computed["USFLUX__slope"], 5.)
        self.assertAlmostEqual(computed["USFLUX__volatility"], 1.)
        self.assertEqual(computed["USFLUX__last"], 59.)
        self.assertEqual(states.shape, (1, len(STATES)))


class MiningAndProtocolTests(unittest.TestCase):
    def test_information_boundary_and_region_purge(self):
        def windows(days, harps, labels):
            start = pd.Timestamp("2012-01-01") + pd.to_timedelta(days, unit="d")
            return pd.DataFrame(dict(start=start, issue=start + pd.Timedelta(hours=12),
                                     prediction_end=start + pd.Timedelta(hours=36), harp=harps, target=labels))
        train = windows([0, 1, 3, 4.75], [1, 2, 3, 4], [0, 1, 1, 0])
        valid = windows([5, 6], [3, 5], [0, 1])
        with self.assertRaises(ValueError):
            assert_clean(train, valid)
        purged = purge_pair(train, valid)
        self.assertEqual(list(purged.harp), [1, 2])
        assert_clean(purged, valid)

    def test_frequent_sets_include_distinct_prefixes(self):
        data = [frozenset("abcd"), frozenset("abcd"), frozenset("bcd"), frozenset("cde")]
        sets = apriori(data, 2, 3)
        self.assertEqual(sets, fp_growth(data, 2, 3))
        self.assertEqual(sets[("b", "c", "d")], 3)
        self.assertEqual(sets[("a", "c", "d")], 2)
        self.assertNotIn(("a", "b", "c", "d"), sets)

    def test_prefixspan_skips_and_counts_once(self):
        sequences = [tuple("ABAC"), tuple("AXC"), tuple("ACC")]
        result = prefixspan(sequences, 2, 3)
        self.assertEqual(result[("A", "C")], 3)
        self.assertTrue(contains_sequence(sequences[0], ("A", "C")))
        self.assertFalse(contains_sequence(sequences[1], ("A", "C"), contiguous=True))

    def test_rule_metrics(self):
        result = rule_metrics(np.array([True, True, False, False, False]),
                              np.array([True, False, False, False, False]))
        self.assertAlmostEqual(result["support"], .2)
        self.assertAlmostEqual(result["confidence"], .5)
        self.assertAlmostEqual(result["lift"], 2.5)
        self.assertAlmostEqual(result["leverage"], .12)
        self.assertAlmostEqual(result["conviction"], 1.6)

    def test_threshold_and_input_validation(self):
        y = np.array([0, 0, 1, 1])
        scores = np.array([.01, .2, .8, .99])
        threshold, tss = validation_threshold(y, scores)
        self.assertEqual(tss, 1)
        self.assertEqual(evaluate(y, scores, threshold)["f1"], 1)
        hss_thr, hss_val = validation_hss_threshold(y, scores)
        self.assertEqual(hss_val, 1.0)
        self.assertEqual(hss_from_counts(2, 0, 0, 2), 1.0)
        self.assertTrue(np.isnan(input_frame(pd.DataFrame({"f": [np.inf]}), ["f"]).f.iat[0]))
        with self.assertRaises(ValueError):
            input_frame(pd.DataFrame({"future_target": [1]}), ["f"])
        with self.assertRaises(FileNotFoundError):
            load_artifact({"file": "missing-model-fixture.joblib"})

    def test_skew_aware_scaler_and_tail_cuts(self):
        rng = np.random.default_rng(42)
        skewed = np.exp(rng.normal(0, 2.5, size=200))
        normal = rng.normal(0, 1.0, size=200)
        binary = (rng.random(200) > 0.7).astype(float)
        x = np.column_stack([skewed, normal, binary])
        scaler = SkewAwareScaler(skew_threshold=1.5).fit(x)
        self.assertTrue(scaler.skew_mask_[0])
        self.assertFalse(scaler.skew_mask_[2])
        z = scaler.transform(x)
        self.assertTrue(np.all(np.isfinite(z)))
        self.assertLess(abs(float(np.mean(z[:, 0]))), 1e-10)
        # Zero-inflated distribution yields strictly increasing cuts
        zero_inflated = np.concatenate([np.zeros(70), np.linspace(0.5, 5.0, 30)])
        cuts = fit_tail_cuts(zero_inflated, (0.50, 0.80, 0.95))
        self.assertTrue(np.all(np.diff(cuts) > 0))
        self.assertGreater(cuts[0], 0.0)

    def test_bounded_preserves_harp_groups(self):
        df = pd.DataFrame({
            "harp": np.repeat(np.arange(20), 10),
            "target": np.concatenate([np.ones(40, dtype=int), np.zeros(160, dtype=int)]),
        })
        sub = bounded(df, 80, seed=42)
        for h in sub.harp.unique():
            self.assertEqual(int((sub.harp == h).sum()), 10)


@unittest.skipUnless(REGISTRY.exists(), "Run the offline pipeline to enable dataset integration tests")
class TrainedIntegrationTests(unittest.TestCase):
    def test_integrity_and_retained_split(self):
        audit = pd.read_csv(RESULTS / "tables" / "dataset_inventory.csv")
        self.assertEqual(len(audit), 7)
        self.assertTrue(audit.integrity.str.contains("verified").all())
        overlaps = pd.read_csv(RESULTS / "tables" / "temporal_overlap.csv")
        retained = overlaps[overlaps.stage == "retained"]
        self.assertEqual(len(retained), 10)
        self.assertTrue(retained.iloc[:, 3:].eq(0).all().all())

    def test_frozen_inference_matches_test_prediction(self):
        import joblib

        context = pd.read_parquet(RESULTS / "predictions" / "test_context.parquet", columns=["window_id", "target"])
        saved = pd.read_parquet(RESULTS / "predictions" / "test_scores.parquet",
                                filters=[("model", "==", ABLATION[-1])])
        merged = context.merge(saved, on="window_id")
        picks = pd.concat([
            merged[merged.target.eq(1) & merged.predicted].head(2),
            merged[merged.target.eq(0) & ~merged.predicted].head(2),
        ])
        ids = picks.window_id.tolist()
        windows = pd.read_parquet(DATA / "processed" / "windows_5.parquet",
                                  filters=[("window_id", "in", ids)]).set_index("window_id").loc[ids]
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        artifact = load_artifact(registry["models"][ABLATION[-1]])
        self.assertFalse(set(artifact["columns"]) & {"target", "event_id", "magnitude", "prediction_end"})
        with threadpool_limits(limits=4):
            scores, flags = predict_historical(windows, artifact, joblib.load(RULE_PATH), joblib.load(REGIME_PATH))
        expected = picks.set_index("window_id").loc[ids]
        np.testing.assert_allclose(scores, expected.score, atol=1e-6)
        np.testing.assert_array_equal(flags, expected.predicted.to_numpy())
