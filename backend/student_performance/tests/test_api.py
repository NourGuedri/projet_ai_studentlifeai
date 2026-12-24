"""Tests des API (jeu SYNTHÉTIQUE dans un dossier temporaire : le vrai CSV et les vrais modèles ne sont pas touchés)."""
import tempfile
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from student_performance.ml import config, train_classification, train_regression
from student_performance.models import PredictionHistory
from student_performance.tests.test_ml_pipeline import make_fake_csv

def make_user(name):
    """Crée un utilisateur quel que soit le modèle User du projet (login par email ou par username)."""
    User = get_user_model()
    try:
        return User.objects.create_user(email=f"{name}@test.local", password="x")
    except TypeError:
        return User.objects.create_user(username=name, password="x")


VALID = {
    "G1": 12, "G2": 13, "studytime": 2, "failures": 0, "absences": 4, "freetime": 3, "goout": 3,
    "health": 4, "age": 17, "Medu": 3, "Fedu": 2, "famsup": "yes", "schoolsup": "no",
    "activities": "yes", "higher": "yes", "internet": "yes", "sex": "F", "school": "GP",
}


class ApiTests(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        (root / "dataset").mkdir()
        cls.csv = root / "dataset" / "student-mat.csv"
        make_fake_csv(cls.csv)
        cls.reg_dir, cls.clf_dir = root / "reg", root / "clf"
        cls.reg = train_regression.train(cls.csv, cls.reg_dir)
        cls.clf = train_classification.train(cls.csv, cls.clf_dir)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        super().tearDownClass()

    def setUp(self):
        for name, val in (("DATASET_PATH", self.csv), ("REGRESSION_DIR", self.reg_dir),
                          ("CLASSIFICATION_DIR", self.clf_dir)):
            p = mock.patch.object(config, name, val)
            p.start()
            self.addCleanup(p.stop)
        self.user = make_user("a")
        self.other = make_user("b")
        self.client.force_authenticate(self.user)

    def test_requires_authentication(self):
        self.client.force_authenticate(None)
        for name in ("sp-dataset-summary", "sp-compare", "sp-history", "sp-models-regression"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 401)
        self.assertEqual(self.client.post(reverse("sp-predict-regression"), {}, format="json").status_code, 401)

    def test_dataset_endpoints(self):
        s = self.client.get(reverse("sp-dataset-summary")).json()
        self.assertEqual(s["n_students"], 300)
        self.assertEqual(s["pass_fail"]["pass"] + s["pass_fail"]["fail"], 300)
        self.assertNotIn("Pass_Fail", s["columns"])
        v = self.client.get(reverse("sp-dataset-visualizations")).json()
        self.assertEqual(len(v["grade_distribution"]), 21)
        self.assertEqual(sum(g["count"] for g in v["grade_distribution"]), 300)

    def test_models_and_compare(self):
        r = self.client.get(reverse("sp-models-regression")).json()
        self.assertEqual(len(r["models"]), 10)
        self.assertEqual(r["selected"]["key"], self.reg["selected"]["key"])
        self.assertEqual([f["name"] for f in r["form_fields"]], self.reg["selected"]["features"])
        c = self.client.get(reverse("sp-models-classification")).json()
        self.assertEqual(len(c["models"]), 10)
        self.assertEqual(sum(m["selected"] for m in c["models"]), 1)
        cmp_ = self.client.get(reverse("sp-compare")).json()
        self.assertEqual(cmp_["regression"]["best"]["key"], self.reg["selected"]["key"])
        self.assertEqual(cmp_["classification"]["best"]["metric"], "f1")

    def test_predict_regression_uses_selected_model_and_saves_history(self):
        r = self.client.post(reverse("sp-predict-regression"), {"inputs": VALID}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertTrue(0 <= body["predicted_grade"] <= 20)
        self.assertEqual(body["algorithm"], self.reg["selected"]["key"])
        self.assertEqual(PredictionHistory.objects.filter(user=self.user).count(), 1)

    def test_predict_classification_uses_selected_model(self):
        r = self.client.post(reverse("sp-predict-classification"), {"inputs": VALID}, format="json").json()
        self.assertIn(r["prediction"], {"Pass", "Fail"})
        self.assertTrue(0 <= r["probability"] <= 1)
        self.assertEqual(r["algorithm"], self.clf["selected"]["key"])

    def test_validation_errors(self):
        bad = {**VALID, "G1": 25, "famsup": "maybe"}
        del bad["age"]
        r = self.client.post(reverse("sp-predict-classification"), {"inputs": bad}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()["inputs"]), {"G1", "famsup", "age"})
        r = self.client.post(reverse("sp-predict-regression"), {"inputs": {}}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertTrue(r.json()["inputs"])

    def test_history_is_private(self):
        PredictionHistory.objects.create(user=self.other, prediction_type="regression", algorithm="svr",
                                         input_data={}, result={"predicted_grade": 1})
        self.client.post(reverse("sp-predict-regression"), {"inputs": VALID}, format="json")
        data = self.client.get(reverse("sp-history")).json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["algorithm"], self.reg["selected"]["key"])
        self.assertEqual(self.client.get(reverse("sp-history") + "?type=classification").json(), [])

    def test_model_not_trained_returns_503(self):
        with mock.patch.object(config, "REGRESSION_DIR", Path(self.tmp.name) / "empty"):
            r = self.client.post(reverse("sp-predict-regression"), {"inputs": VALID}, format="json")
            self.assertEqual(r.status_code, 503)
            self.assertEqual(self.client.get(reverse("sp-models-regression")).status_code, 503)
            self.assertFalse(self.client.get(reverse("sp-compare")).json()["regression"]["available"])
