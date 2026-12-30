from django.urls import path
from rest_framework.routers import SimpleRouter

from . import api, courses, emails, extras
from .models import Availability, CourseException, Event, Goal, RecurringEvent, StudySession, Task

router = SimpleRouter()
for name, model in (("courses", RecurringEvent), ("events", Event), ("availability", Availability), ("tasks", Task), ("goals", Goal), ("exceptions", CourseException)):
    router.register(name, api.crud(model), basename=name)

# Les séances ne se créent que par validation d'une proposition.
urlpatterns = [
    path("week/", api.week),
    path("generate/", api.generate),
    path("apply/", api.apply),
    path("sessions/<int:pk>/", api.crud(StudySession).as_view({"delete": "destroy"})),
    path("sessions/<int:pk>/done/", extras.session_done),
    path("courses-bulk/", courses.bulk),
    path("email-changes/", emails.changes),
    path("email-changes/<int:pk>/", emails.decide),
    path("assistant/", extras.assistant),
    path("suggestions/", extras.suggestions),
    path("import-timetable/", extras.import_timetable),
] + router.urls
