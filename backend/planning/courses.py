"""Enregistrement groupé des cours validés et conservation de l'historique."""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Event, RecurringEvent


def overlapping(user, c, others):
    """Cours et événements qui chevauchent le cours c (dictionnaire validé)."""
    found = [o.title for o in others if o.weekday == c["weekday"] and o.start < c["end"] and o.end > c["start"]
             and o.valid_from <= c["valid_to"] and o.valid_to >= c["valid_from"]]
    events = Event.objects.filter(owner=user, date__range=(max(c["valid_from"], timezone.localdate()), c["valid_to"]),
                                  start__lt=c["end"], end__gt=c["start"])
    return found + [f"{e.title} ({e.date:%d/%m})" for e in events if e.date.weekday() == c["weekday"]]


class Course(serializers.ModelSerializer):
    class Meta:
        model = RecurringEvent
        exclude = ["owner"]

    def validate(self, data):
        if data["end"] <= data["start"] or data["valid_to"] < data["valid_from"]:
            raise serializers.ValidationError("Horaires ou dates incohérents.")
        return data


@api_view(["POST"])
@transaction.atomic
def bulk(request):
    """Tout ou rien. Sans confirmation, signale d'abord conflits et doublons."""
    rows = request.data.get("courses")
    if not isinstance(rows, list) or not 0 < len(rows) <= 100:
        return Response({"detail": "Entre 1 et 100 cours attendus."}, status=400)
    serializer = Course(data=rows, many=True)
    if not serializer.is_valid():
        bad = ", ".join(str(n + 1) for n, e in enumerate(serializer.errors) if e)
        return Response({"detail": f"Cours à corriger (ligne {bad}). Rien n'a été enregistré."}, status=400)
    user = request.user
    existing = list(RecurringEvent.objects.filter(owner=user))
    new, duplicates, conflicts = [], [], []
    for c in serializer.validated_data:
        same = any(o.title.casefold() == c["title"].casefold() and (o.weekday, o.start, o.end) == (c["weekday"], c["start"], c["end"])
                   and o.valid_from <= c["valid_to"] and o.valid_to >= c["valid_from"] for o in existing)
        if same:
            duplicates.append(c["title"])
            continue
        clash = overlapping(user, c, existing)
        if clash:
            conflicts.append(f"{c['title']} chevauche {', '.join(clash)}")
        item = RecurringEvent(owner=user, **c)
        existing.append(item)
        new.append(item)
    if (conflicts or duplicates) and request.data.get("confirm") is not True:
        return Response({"saved": False, "conflicts": conflicts, "duplicates": duplicates})
    for item in new:
        item.save()
    return Response({"saved": True, "created": len(new), "duplicates": duplicates, "conflicts": conflicts})


def update_course(serializer):
    """Un changement en cours de semestre crée une nouvelle version ; le passé reste intact."""
    course, data, today = serializer.instance, serializer.validated_data, timezone.localdate()
    changed = any(k in data and data[k] != getattr(course, k) for k in ("title", "weekday", "start", "end", "room"))
    if not (changed and course.valid_from < today <= course.valid_to):
        serializer.save()
        return
    values = {f: data.get(f, getattr(course, f)) for f in ("title", "weekday", "start", "end", "room", "valid_to")}
    values["valid_to"] = max(values["valid_to"], today)
    with transaction.atomic():
        new = RecurringEvent.objects.create(owner=course.owner, valid_from=today, **values)
        future = course.exceptions.filter(date__gte=today)
        if new.weekday == course.weekday:
            future.update(course=new)
        else:
            future.delete()
        course.valid_to = today - timedelta(1)
        course.save(update_fields=["valid_to"])
    serializer.instance = new


def delete_course(course):
    today = timezone.localdate()
    if course.valid_from >= today:
        course.delete()
    elif course.valid_to >= today:
        course.valid_to = today - timedelta(1)
        course.save(update_fields=["valid_to"])
    else:
        raise serializers.ValidationError({"detail": "Ce cours terminé est conservé dans l'historique."})
