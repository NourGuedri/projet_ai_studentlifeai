"""Rappels automatiques de séance (notifications dans l'application).

Deux messages seulement, pour ne pas harceler l'étudiant (un rappel trop insistant fait abandonner) :
  1. le jour même : « Séance aujourd'hui », avec l'option version courte si le temps manque ;
  2. le lendemain d'une séance manquée : un message bienveillant, jamais culpabilisant.
Chaque message n'est envoyé qu'une fois par séance. L'étudiant peut les couper dans son profil sportif.

Déclenchement : quand l'étudiant ouvre l'application (voir notifications.services.run_reminders), ou pour
tout le monde en une fois avec `python manage.py send_sport_reminders` (tâche planifiée du matin).
"""

from datetime import timedelta

from django.utils import timezone

from notifications.services import notify

from .models import Session, SportProfile


def send_reminders(user, today=None):
    """Envoie les rappels dus pour cet étudiant. Retourne le nombre de notifications créées."""
    profile = SportProfile.objects.filter(student=user).only("reminders_enabled").first()
    if profile is None or not profile.reminders_enabled:
        return 0
    today = today or timezone.localdate()
    now = timezone.now()
    planned = Session.objects.filter(plan__student=user, plan__active=True, status="planned")
    created = 0

    for s in planned.filter(date=today, reminder_sent_at__isnull=True):
        hint = " Peu de temps ? Utilisez la version courte (15 min)." if s.minutes > 15 else ""
        notify(user, "Séance de sport aujourd'hui",
               f"{s.title} : {s.minutes} min.{hint}", link="/sport", kind="info")
        s.reminder_sent_at = now
        s.save(update_fields=["reminder_sent_at"])
        created += 1

    for s in planned.filter(date=today - timedelta(days=1), missed_notice_sent_at__isnull=True):
        notify(user, "Séance d'hier pas faite : ce n'est pas grave",
               f"« {s.title} » peut être déplacée ou faite en version courte. Reprendre doucement vaut mieux "
               "que tout arrêter.", link="/sport", kind="warning")
        s.missed_notice_sent_at = now
        s.save(update_fields=["missed_notice_sent_at"])
        created += 1
    return created


def send_all(today=None):
    """Rappels pour tous les étudiants qui ont un programme actif. Retourne le total."""
    from django.contrib.auth import get_user_model
    users = get_user_model().objects.filter(training_plans__active=True).distinct()
    return sum(send_reminders(u, today) for u in users)
