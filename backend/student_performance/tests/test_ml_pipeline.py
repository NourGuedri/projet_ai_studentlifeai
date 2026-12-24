"""Tests du pipeline ML sur un jeu SYNTHÉTIQUE (uniquement pour tester le code).

Les vrais résultats proviennent de student-mat.csv via les scripts d'entraînement.
"""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from student_performance.ml import config, predict, train_classification, train_regression
from student_performance.ml.preprocessing import load_dataset, make_xy


def make_fake_csv(path: Path, n=300, seed=0):
    rng = np.random.default_rng(seed)
    yn = lambda: rng.choice(["yes", "no"], n)
    g1 = rng.integers(3, 19, n)
    g2 = np.clip(g1 + rng.integers(-2, 3, n), 0, 20)
    g3 = np.clip(g2 + rng.integers(-2, 3, n), 0, 20)
    df = pd.DataFrame({
        "school": rng.choice(["GP", "MS"], n), "sex": rng.choice(["F", "M"], n),
        "age": rng.integers(15, 22, n), "Medu": rng.integers(0, 5, n), "Fedu": rng.integers(0, 5, n),
        "studytime": rng.integers(1, 5, n), "failures": rng.integers(0, 4, n),
        "schoolsup": yn(), "famsup": yn(), "activities": yn(), "higher": yn(), "internet": yn(),
        "freetime": rng.integers(1, 6, n), "goout": rng.integers(1, 6, n),
        "health": rng.integers(1, 6, n), "absences": rng.integers(0, 30, n),
        "G1": g1, "G2": g2, "G3": g3,
    })
    df.to_csv(path, sep=";", index=False)
    return df


class MLPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.csv = root / "student-mat.csv"
        make_fake_csv(cls.csv)
        cls.before = cls.csv.read_bytes()
        cls.reg_dir, cls.clf_dir = root / "reg", root / "clf"
        cls.reg = train_regression.train(cls.csv, cls.reg_dir)
        cls.clf = train_classification.train(cls.csv, cls.clf_dir)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_g3_never_in_features(self):
        for fs in config.FEATURE_SETS.values():
            self.assertNotIn("G3", fs)
        with self.assertRaises(ValueError):
            make_xy(load_dataset(self.csv), ["G1", "G3"])

    def test_csv_unchanged_and_no_pass_fail(self):
        self.assertEqual(self.csv.read_bytes(), self.before)
        self.assertNotIn("Pass_Fail", load_dataset(self.csv).columns)

    def test_all_models_compared_but_only_best_saved(self):
        self.assertEqual(len(self.reg["models"]), 10)
        self.assertEqual(len(self.clf["models"]), 10)
        for d in (self.reg_dir, self.clf_dir):
            files = sorted(f.name for f in d.iterdir())
            self.assertEqual(files, ["best_model.joblib", "metrics.json"])

    def test_split_follows_course_tp(self):
        self.assertEqual(self.reg["split"]["test_size"], 0.33)
        self.assertEqual(self.reg["split"]["random_state"], 0)
        self.assertEqual(self.reg["split"]["n_train"] + self.reg["split"]["n_test"], 300)

    def test_best_model_selected_on_test_metrics_holdout(self):
        reg_best = min(self.reg["models"], key=lambda k: self.reg["models"][k]["test"]["rmse"])
        clf_best = max(self.clf["models"], key=lambda k: self.clf["models"][k]["test"]["f1"])
        self.assertNotIn("cv", next(iter(self.reg["models"].values())))
        self.assertEqual(self.reg["selected"]["key"], reg_best)
        self.assertEqual(self.clf["selected"]["key"], clf_best)

    def test_metrics_present(self):
        m = next(iter(self.reg["models"].values()))["test"]
        self.assertEqual(set(m), {"mae", "mse", "rmse", "r2", "explained_variance"})
        c = next(iter(self.clf["models"].values()))["test"]
        self.assertEqual(set(c), {"accuracy", "precision", "recall", "f1", "confusion_matrix", "report"})
        self.assertEqual(set(c["report"]), {"Fail", "Pass"})

    def test_predictions_use_selected_model(self):
        row = load_dataset(self.csv).iloc[0].to_dict()
        old = (config.REGRESSION_DIR, config.CLASSIFICATION_DIR)
        config.REGRESSION_DIR, config.CLASSIFICATION_DIR = self.reg_dir, self.clf_dir
        try:
            g = predict.predict_grade(row)
            self.assertTrue(0 <= g["predicted_grade"] <= 20)
            self.assertEqual(g["model_key"], self.reg["selected"]["key"])
            r = predict.predict_success(row)
            self.assertIn(r["prediction"], {"Pass", "Fail"})
            self.assertEqual(r["model_key"], self.clf["selected"]["key"])
            self.assertTrue(0 <= r["probability"] <= 1)
        finally:
            config.REGRESSION_DIR, config.CLASSIFICATION_DIR = old

    def test_untrained_model_error(self):
        old = config.REGRESSION_DIR
        config.REGRESSION_DIR = Path(self.tmp.name) / "empty"
        try:
            with self.assertRaises(predict.ModelNotTrainedError):
                predict.predict_grade({})
        finally:
            config.REGRESSION_DIR = old


if __name__ == "__main__":
    unittest.main()
