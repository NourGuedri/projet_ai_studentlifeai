from django.conf import settings
from django.db import models


class Owned(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")

    class Meta:
        abstract = True


class Slot(Owned):
    start = models.TimeField()
    end = models.TimeField()

    class Meta:
        abstract = True
        ordering = ["start", "id"]


class RecurringEvent(Slot):
    title = models.CharField(max_length=150)
    weekday = models.PositiveSmallIntegerField(choices=list(enumerate("Lundi Mardi Mercredi Jeudi Vendredi Samedi Dimanche".split())))
    room = models.CharField(max_length=60, blank=True)
    valid_from = models.DateField()
    valid_to = models.DateField()


class Event(Slot):
    CATEGORIES = [(c, c) for c in ("examen", "reunion", "projet", "sport", "personnel")]
    title = models.CharField(max_length=150)
    date = models.DateField()
    category = models.CharField(max_length=12, choices=CATEGORIES, default="personnel")


class Availability(Slot):
    LEVELS = [("preferred", "Préféré"), ("ok", "Si nécessaire"), ("avoid", "À éviter")]
    weekday = models.PositiveSmallIntegerField(choices=RecurringEvent._meta.get_field("weekday").choices)
    level = models.CharField(max_length=10, choices=LEVELS, default="preferred")


class Task(Owned):
    title = models.CharField(max_length=200)
    due_date = models.DateField(null=True, blank=True)
    minutes = models.PositiveIntegerField(default=60)
    priority = models.PositiveSmallIntegerField(choices=[(1, "Faible"), (2, "Moyenne"), (3, "Élevée")], default=2)
    done = models.BooleanField(default=False)
    category = models.CharField(max_length=12, default="revision", choices=[(c, c) for c in ("revision", "projet", "sport", "personnel")])
    goal = models.ForeignKey("Goal", null=True, blank=True, on_delete=models.SET_NULL, related_name="tasks")
    source = models.CharField(max_length=250, blank=True)


class StudySession(Slot):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="sessions")
    date = models.DateField()
    done = models.BooleanField(default=False)


class Goal(Owned):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=60, blank=True)
    start_date = models.DateField()
    due_date = models.DateField()
    progress = models.PositiveSmallIntegerField(default=0)  # manuel si aucune tâche liée


class CourseException(Owned):
    """Une séance annulée (new_date vide) ou déplacée, sans toucher au reste du semestre."""
    course = models.ForeignKey(RecurringEvent, on_delete=models.CASCADE, related_name="exceptions")
    date = models.DateField()
    new_date = models.DateField(null=True, blank=True)
    new_start = models.TimeField(null=True, blank=True)
    new_end = models.TimeField(null=True, blank=True)


class EmailChange(Owned):
    """Changement lu dans un e-mail important, en attente de la décision de l'étudiant."""
    email_id = models.PositiveIntegerField()
    kind = models.CharField(max_length=12)  # rattrapage, annulation, examen, aucun
    title = models.CharField(max_length=150, blank=True)
    date = models.DateField(null=True, blank=True)
    start = models.TimeField(null=True, blank=True)
    end = models.TimeField(null=True, blank=True)
    room = models.CharField(max_length=60, blank=True)
    status = models.CharField(max_length=10, default="pending")
