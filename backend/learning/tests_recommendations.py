from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from profiles.models import Certification, Skill, StudentProfile

from . import recommender
from .models import Course, Enrollment, Formation, Quiz, QuizAttempt


class FormationSearchAndRecommendationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.student = User.objects.create_user(email="s@example.com", password="password123", role="student")
        self.teacher = User.objects.create_user(email="t@example.com", password="password123", role="teacher")
        mk = lambda title, desc, cat, level="beginner", pub=True: Formation.objects.create(
            teacher=self.teacher, title=title, description=desc, category=cat, level=level, is_published=pub)
        self.py = mk("Python pour la data", "Pandas, numpy et visualisation", "Data")
        self.ml = mk("Machine Learning avec scikit-learn", "Apprentissage automatique", "IA", "intermediate")
        self.web = mk("Développement web avec Django", "Backend et API REST", "Web")
        self.draft = mk("Python avancé (brouillon)", "Pas encore publié", "Data", pub=False)
        for f in (self.py, self.ml, self.web):
            f.lessons.create(title="Leçon 1", order=1)
        self.client = APIClient()
        self.client.force_authenticate(self.student)

    def ids(self, response):
        return [row["id"] for row in response.json()]

    def test_search_ignores_derja_and_ranks_title_matches(self):
        res = self.client.get("/api/learning/formations/", {"search": "nheb n9ra python"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.ids(res)[0], self.py.id)
        self.assertNotIn(self.draft.id, self.ids(res))  # brouillon d'un autre enseignant invisible

    def test_search_synonyms_and_filters(self):
        self.assertIn(self.ml.id, self.ids(self.client.get("/api/learning/formations/", {"search": "ia"})))
        self.assertEqual(self.ids(self.client.get("/api/learning/formations/", {"category": "Web"})), [self.web.id])
        self.assertEqual(self.ids(self.client.get("/api/learning/formations/", {"level": "intermediate"})), [self.ml.id])
        self.assertEqual(self.ids(self.client.get("/api/learning/formations/", {"search": "cuisine"})), [])

    def test_categories(self):
        self.assertEqual(self.client.get("/api/learning/formations/categories/").json(), ["Data", "IA", "Web"])

    def test_recommendations_use_skills_weak_quiz_and_certifications(self):
        profile = StudentProfile.objects.create(user=self.student)
        Skill.objects.create(profile=profile, name="Python", level="beginner")
        course = Course.objects.create(owner=self.student, title="Machine Learning", subject="IA", content="x")
        quiz = Quiz.objects.create(owner=self.teacher, title="Quiz ML", course=course)
        QuizAttempt.objects.create(user=self.student, quiz=quiz, score=2, total=10)
        res = self.client.get("/api/learning/formations/recommended/").json()
        self.assertTrue(res["personalized"])
        by_id = {row["id"]: row for row in res["results"]}
        self.assertIn(self.ml.id, by_id)
        self.assertIn(self.py.id, by_id)
        self.assertNotIn(self.web.id, by_id)  # rien dans le profil ne s'en approche
        self.assertTrue(any("Point à renforcer" in r for r in by_id[self.ml.id]["reasons"]))
        self.assertTrue(any("Compétence" in r for r in by_id[self.py.id]["reasons"]))
        self.assertEqual(res["results"][0]["id"], self.ml.id)  # la lacune (20 %) passe avant la simple compétence

    def test_enrolled_formations_are_not_recommended(self):
        profile = StudentProfile.objects.create(user=self.student)
        Skill.objects.create(profile=profile, name="Python")
        Enrollment.objects.create(user=self.student, formation=self.py)
        ids = [r["id"] for r in self.client.get("/api/learning/formations/recommended/").json()["results"]]
        self.assertNotIn(self.py.id, ids)

    def test_empty_profile_falls_back_to_popular(self):
        res = self.client.get("/api/learning/formations/recommended/").json()
        self.assertFalse(res["personalized"])
        self.assertEqual(len(res["results"]), 3)
        self.assertEqual(res["results"][0]["match"], 0)

    def test_owned_certification_lowers_score(self):
        profile = StudentProfile.objects.create(user=self.student)
        Skill.objects.create(profile=profile, name="Python")
        before = {r["id"]: r["match"] for r in self.client.get("/api/learning/formations/recommended/").json()["results"]}
        Certification.objects.create(profile=profile, name="Python pour la data - certificat")
        after = {r["id"]: r["match"] for r in self.client.get("/api/learning/formations/recommended/").json()["results"]}
        self.assertLess(after[self.py.id], before[self.py.id])

    def test_completing_all_lessons_adds_attestation_once(self):
        lesson = self.web.lessons.first()
        self.client.post(f"/api/learning/formations/{self.web.id}/enroll/")
        url = f"/api/learning/formations/{self.web.id}/toggle-lesson/"
        self.client.post(url, {"lesson_id": lesson.id}, format="json")
        self.client.post(url, {"lesson_id": lesson.id}, format="json")  # décoché
        self.client.post(url, {"lesson_id": lesson.id}, format="json")  # recoché
        certs = Certification.objects.filter(profile__user=self.student)
        self.assertEqual(certs.count(), 1)
        self.assertIn("Django", certs.first().name)

    def test_tokens_helper(self):
        self.assertEqual(recommender.tokens("Chnewa nheb Python?"), {"python"})
