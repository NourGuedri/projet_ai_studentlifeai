from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Availability, RecurringEvent, StudySession, Task


class PlanningTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("a@x.tn", "Motdepasse123!")
        self.client.force_authenticate(self.user)
        self.day = timezone.localdate() + timedelta(1)
        Availability.objects.create(owner=self.user, weekday=self.day.weekday(), start="08:00", end="12:00")
        RecurringEvent.objects.create(owner=self.user, title="Réseaux", weekday=self.day.weekday(), start="08:00", end="10:00",
                                      valid_from=self.day, valid_to=self.day)
        self.task = Task.objects.create(owner=self.user, title="Rapport")

    def generate(self):
        return self.client.post("/api/planning/generate/", {"start": self.day.isoformat()}, format="json").data

    def apply(self, items):
        return self.client.post("/api/planning/apply/", {"items": items}, format="json")

    def test_nothing_saved_before_validation_and_course_respected(self):
        items = self.generate()["items"]
        self.assertEqual(items[0]["start"], "10:15")
        self.assertEqual(StudySession.objects.count(), 0)
        self.assertEqual(self.apply(items).status_code, 200)
        self.assertEqual(StudySession.objects.count(), 1)

    def test_course_slot_refused(self):
        items = [{"task": self.task.id, "date": self.day.isoformat(), "start": "09:00", "end": "10:00"}]
        self.assertEqual(self.apply(items).status_code, 400)

    def test_conflict_is_proposed_not_applied(self):
        s = StudySession.objects.create(owner=self.user, task=self.task, date=self.day, start="09:00", end="10:00")
        self.assertEqual(self.generate()["items"][0]["session"], s.id)
        s.refresh_from_db()
        self.assertEqual(s.start.hour, 9)

    def test_other_user_sees_nothing(self):
        self.client.force_authenticate(get_user_model().objects.create_user("b@x.tn", "Motdepasse123!"))
        self.assertEqual(self.client.get("/api/planning/tasks/").data, [])
        self.assertEqual(self.client.delete(f"/api/planning/tasks/{self.task.id}/").status_code, 404)

    def test_cancelled_course_frees_slot(self):
        course = RecurringEvent.objects.get()
        self.client.post("/api/planning/exceptions/", {"course": course.id, "date": self.day.isoformat()}, format="json")
        self.assertEqual(self.generate()["items"][0]["start"], "08:00")

    def test_assistant_does_not_duplicate_and_import_saves_nothing(self):
        Task.objects.filter(pk=self.task.pk).update(due_date=self.day)
        for _ in range(2):
            self.assertEqual(self.client.get("/api/planning/assistant/").status_code, 200)
        self.assertEqual(self.user.notifications.filter(title="Planning").count(), 1)
        self.assertEqual(self.client.get("/api/planning/suggestions/").data, [])

    def test_reminder_command(self):
        from django.core.management import call_command

        Task.objects.filter(pk=self.task.pk).update(due_date=self.day)
        call_command("send_planning_reminders")
        self.assertTrue(self.user.notifications.filter(title="Planning").exists())
