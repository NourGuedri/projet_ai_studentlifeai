"""Assistant, rappels, intégrations et import d'emploi du temps."""
from datetime import timedelta

from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from learning.models import QuizAttempt
from mails.models import EmailMessage
from meetings.models import Meeting
from notifications.models import Notification
from notifications.services import notify

from . import scheduler
from .imports import readers, service
from .models import Event, StudySession, Task


@api_view(["POST"])
def session_done(request, pk):
    session = get_object_or_404(StudySession, pk=pk, owner=request.user)
    if session.date > scheduler.now()[0]:
        return Response({"detail": "Cette séance n'a pas encore eu lieu."}, status=400)
    session.done = not session.done
    session.save(update_fields=["done"])
    return Response({"done": session.done})


def alerts(user):
    today = scheduler.now()[0]
    soon = today + timedelta(2)
    for t in Task.objects.filter(owner=user, done=False, due_date__lte=soon):
        yield f"{'Tâche en retard' if t.due_date < today else 'Échéance proche'} : {t.title} ({t.due_date:%d/%m})."
    for e in Event.objects.filter(owner=user, date__range=(today, today + timedelta(7))):
        if e.category == "examen":
            yield f"Examen « {e.title} » le {e.date:%d/%m} : prévoyez une révision."
        elif e.date <= soon:
            yield f"À venir le {e.date:%d/%m} : {e.title}."
    for n in range(7):
        d = today + timedelta(n)
        rows = scheduler.fixed(user, d) + [(scheduler.mins(s.start), scheduler.mins(s.end), s.task.title)
                                           for s in StudySession.objects.filter(owner=user, date=d).select_related("task")]
        if any(scheduler.overlaps(r[0], r[1], rows[i + 1:]) for i, r in enumerate(rows)):
            yield f"Conflit le {d:%d/%m} : lancez la génération pour voir une réorganisation."


def remind(user):
    messages = list(alerts(user))
    for text in messages:  # un même rappel n'est envoyé qu'une fois
        if not Notification.objects.filter(user=user, title="Planning", message=text).exists():
            notify(user, "Planning", text, link="/planning", kind="warning")
    return messages


@api_view(["GET"])
def assistant(request):
    user, today = request.user, scheduler.now()[0]
    messages = remind(user)
    monday = today - timedelta(today.weekday())
    sessions = StudySession.objects.filter(owner=user, date__range=(monday, monday + timedelta(6)))
    total = sessions.count()
    return Response({"messages": messages, "progress": round(100 * sessions.filter(done=True).count() / total) if total else 0})


@api_view(["GET"])
def suggestions(request):
    """Tâches proposées par les autres modules. Rien n'est créé sans le choix de l'étudiant."""
    user = request.user
    found = []
    for kind, rows in (("Réunion", Meeting.objects.filter(owner=user)), ("E-mail", EmailMessage.objects.filter(owner=user))):
        for row in rows:
            for t in row.tasks or []:
                found.append({"title": t["title"][:200], "due_date": t.get("due_date"), "source": f"{kind} {row.id} : {t['title']}"[:250],
                              "from": kind, "assignee": t.get("assignee", "")})
    scores = {}
    for a in QuizAttempt.objects.filter(user=user, quiz__course__owner=user).select_related("quiz__course").order_by("-created_at"):
        if a.total:
            scores.setdefault(a.quiz.course, []).append(100 * a.score / a.total)
    for course, values in scores.items():
        if sum(values[:3]) / len(values[:3]) < 60:
            found.append({"title": f"Réviser {course.title}"[:200], "due_date": None, "source": f"Révision {course.id}", "from": "Quiz", "assignee": ""})
    used = set(Task.objects.filter(owner=user).values_list("source", flat=True))
    return Response([f for f in found if f["source"] not in used])


@api_view(["POST"])
def import_timetable(request):
    """Aperçu à vérifier. Lecture locale, rien n'est enregistré ni conservé."""
    file = request.FILES.get("file")
    if not file or file.size > readers.MAX_SIZE:
        return Response({"detail": "Choisissez un fichier non vide de 10 Mo maximum."}, status=400)
    try:
        return Response(service.extract(file.name, file.read()))
    except readers.ImportFileError as exc:
        return Response({"detail": str(exc)}, status=400)
