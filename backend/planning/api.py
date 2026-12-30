from datetime import timedelta

from django.db import transaction
from django.utils.dateparse import parse_date
from rest_framework import serializers, viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from . import courses, scheduler
from .models import Availability, CourseException, Event, Goal, RecurringEvent, StudySession, Task


class Base(serializers.ModelSerializer):
    def validate(self, data):
        def get(name):
            return data.get(name, getattr(self.instance, name, None))
        if get("start") and get("end") <= get("start"):
            raise serializers.ValidationError("L'heure de fin doit suivre l'heure de début.")
        if get("valid_from") and get("valid_to") < get("valid_from"):
            raise serializers.ValidationError("La date de fin précède la date de début.")
        user = self.context["request"].user
        for name in ("goal", "course"):
            if data.get(name) and data[name].owner_id != user.id:
                raise serializers.ValidationError({name: "Élément introuvable."})
        course, day = get("course") if "date" in data else None, get("date")
        if course and (day.weekday() != course.weekday or not course.valid_from <= day <= course.valid_to
                       or course.exceptions.filter(date=day).exclude(pk=getattr(self.instance, "pk", None)).exists()):
            raise serializers.ValidationError("Aucune séance de ce cours à modifier à cette date.")
        if get("new_date") and get("new_start") and get("new_end") and get("new_end") <= get("new_start"):
            raise serializers.ValidationError("Horaire invalide.")
        return data


def crud(model):
    meta = type("Meta", (), {"model": model, "exclude": ["owner"]})
    fields = {"Meta": meta}
    if model is Goal:
        fields["percent"] = serializers.SerializerMethodField()
        fields["get_percent"] = lambda self, g: (
            round(100 * g.tasks.filter(done=True).count() / g.tasks.count()) if g.tasks.exists() else min(g.progress, 100))
    if model is Event:
        fields["to_representation"] = lambda self, e: {
            **Base.to_representation(self, e),
            "conflicts": [b[2] for b in scheduler.fixed(e.owner, e.date)
                          if (b[3], b[4]) != ("event", e.id) and scheduler.overlaps(scheduler.mins(e.start), scheduler.mins(e.end), [b])]}
    serializer = type(f"{model.__name__}Serializer", (Base,), fields)

    class ViewSet(viewsets.ModelViewSet):
        serializer_class = serializer

        def get_queryset(self):
            return model.objects.filter(owner=self.request.user).order_by("id")

        def perform_create(self, s):
            s.save(owner=self.request.user)

        def perform_update(self, s):
            courses.update_course(s) if model is RecurringEvent else s.save()

        def perform_destroy(self, row):
            courses.delete_course(row) if model is RecurringEvent else row.delete()

    return ViewSet


def day_param(value):
    try:
        day = parse_date(str(value))
    except ValueError:
        day = None
    if not day:
        raise serializers.ValidationError({"date": "Date invalide."})
    return day


@api_view(["GET"])
def week(request):
    first = day_param(request.query_params.get("start"))
    out = []
    try:
        count = min(max(int(request.query_params.get("days", 7)), 1), 42)
    except ValueError:
        count = 7
    categories = dict(Event.objects.filter(owner=request.user).values_list("id", "category"))
    for n in range(count):
        d = first + timedelta(n)
        rows = scheduler.fixed(request.user, d) + [
            (scheduler.mins(s.start), scheduler.mins(s.end), s.task.title, "session", s.id, s.done, s.task_id)
            for s in StudySession.objects.filter(owner=request.user, date=d).select_related("task")]
        for i, (start, end, title, kind, pk, *extra) in enumerate(rows):
            others = rows[:i] + rows[i + 1:]
            out.append({"date": d.isoformat(), "start": scheduler.clock(start), "end": scheduler.clock(end),
                        "title": title, "kind": kind, "id": pk, **dict(zip(("done", "task"), extra)), "category": categories.get(pk) if kind == "event" else None, "conflict": bool(scheduler.overlaps(start, end, others))})
    return Response(sorted(out, key=lambda x: (x["date"], x["start"])))


class Options(serializers.Serializer):
    start = serializers.DateField()
    span = serializers.IntegerField(required=False, min_value=1, max_value=31)
    length = serializers.IntegerField(required=False, min_value=15, max_value=240)
    pause = serializers.IntegerField(required=False, min_value=0, max_value=120)
    daily_max = serializers.IntegerField(required=False, min_value=30, max_value=720)
    earliest = serializers.TimeField(required=False)
    latest = serializers.TimeField(required=False)
    priority = serializers.IntegerField(required=False, min_value=1, max_value=3)
    revision = serializers.IntegerField(required=False, min_value=0, max_value=240)
    categories = serializers.ListField(child=serializers.CharField(), required=False)


@api_view(["POST"])
def generate(request):
    options = Options(data=request.data)
    options.is_valid(raise_exception=True)
    values = dict(options.validated_data)
    for key in ("earliest", "latest"):
        if key in values:
            values[key] = scheduler.mins(values[key])
    return Response(scheduler.propose(request.user, values.pop("start"), **values))


class Item(serializers.Serializer):
    task = serializers.IntegerField(required=False, allow_null=True)
    revision = serializers.RegexField(r"^revision:\d{4}-\d{1,2}:.+", required=False, allow_blank=True, max_length=250)
    due = serializers.DateField(required=False, allow_null=True)
    session = serializers.IntegerField(required=False, allow_null=True)
    date = serializers.DateField()
    start = serializers.TimeField()
    end = serializers.TimeField()


@api_view(["POST"])
@transaction.atomic
def apply(request):
    """Enregistre uniquement ce que l'étudiant a validé, après revérification."""
    serializer = Item(data=request.data.get("items"), many=True)
    serializer.is_valid(raise_exception=True)
    items, user = serializer.validated_data, request.user
    mine = StudySession.objects.filter(owner=user)
    moved = {i["session"] for i in items if i.get("session")}
    taken = []
    for i in items:
        task = Task.objects.filter(owner=user, pk=i.get("task"), done=False).first()
        key = i.get("revision")
        if not task and key and not i.get("task"):  # la révision devient une tâche seulement à la validation
            minutes = sum(scheduler.mins(o["end"]) - scheduler.mins(o["start"]) for o in items if o.get("revision") == key)
            task, _ = Task.objects.get_or_create(owner=user, source=key, defaults={
                "title": f"Révision : {key.split(':', 2)[2]}"[:200], "minutes": max(minutes, 1), "due_date": i.get("due")})
        session = mine.filter(pk=i.get("session"), task=task).first()
        d, start, end = i["date"], scheduler.mins(i["start"]), scheduler.mins(i["end"])
        busy = scheduler.fixed(user, d) + [b for day, *b in taken if day == d] + [
            (scheduler.mins(s.start), scheduler.mins(s.end)) for s in mine.filter(date=d).exclude(pk__in=moved)]
        today, minute = scheduler.now()
        if (not task or (i.get("session") and not session) or end <= start or (d, start) < (today, minute)
                or (task.due_date and today <= task.due_date < d)
                or scheduler.overlaps(start, end, busy) or not scheduler.allowed(user, d, start, end)):
            raise serializers.ValidationError({"detail": f"Créneau refusé le {d:%d/%m} à {i['start']:%H:%M}. Rien n'a été enregistré."})
        taken.append((d, start, end))
        session = session or StudySession(owner=user, task=task)
        session.date, session.start, session.end = d, i["start"], i["end"]
        session.save()
    return Response({"saved": len(items)})
