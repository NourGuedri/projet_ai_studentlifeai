"""Moderation rule: a formation or quiz is only removed once enough of its participants reported it.

A report alone never deletes anything. An administrator can only unpublish or delete a formation
(or one of its quizzes) when the number of open reports is MORE THAN HALF of the formation's
participants (its enrolled students), and never fewer than REPORT_MIN_REPORTS reports (2 by default).

    10 participants -> 6 reports needed      3 participants -> 2      0 participants -> 2 (the minimum)

Closing a report without touching the content, or dismissing it, is always possible.
"""
from django.conf import settings
from rest_framework.exceptions import ValidationError

from learning.models import Enrollment, Quiz

from .models import Report


def min_reports():
    return max(1, int(getattr(settings, "REPORT_MIN_REPORTS", 2)))


def participants(target_type, target_id):
    """Students enrolled in the formation (for a quiz: in the formation it belongs to)."""
    formation_id = target_id
    if target_type == "quiz":
        formation_id = Quiz.objects.filter(pk=target_id).values_list("formation_id", flat=True).first()
    return Enrollment.objects.filter(formation_id=formation_id).count() if formation_id else 0


def required_for(participant_count):
    """More than half of the participants, with a floor of `min_reports()`."""
    return max(min_reports(), participant_count // 2 + 1)


def required_reports(target_type, target_id):
    return required_for(participants(target_type, target_id))


def open_report_count(target_type, target_id):
    """Open reports on this content. A person can only have one open report per content,
    so this is also the number of different people who reported it."""
    return Report.objects.filter(status="open", target_type=target_type, target_id=target_id).count()


def require_enough_reports(target_type, target_id, verb):
    people = participants(target_type, target_id)
    needed, count = required_for(people), open_report_count(target_type, target_id)
    if count < needed:
        raise ValidationError(
            f"Impossible de {verb} ce contenu : {count} signalement(s) ouvert(s), il en faut au moins {needed} "
            f"(plus de la moitié des {people} inscrit(s), avec un minimum de {min_reports()})."
        )
