"""Helpers every module can call to notify a user.

    from notifications.services import notify
    notify(user, "Planning mis à jour", "Votre cours de jeudi est annulé.", link="/planning", kind="warning")
"""
import logging

from django.core.cache import cache

from .models import Notification

logger = logging.getLogger(__name__)

KINDS = {k for k, _ in Notification.KINDS}


def _clean_link(link):
    # Only internal frontend paths: never let a notification send the user to another site.
    link = (link or "").strip()
    return link[:200] if link.startswith("/") and not link.startswith("//") else ""


def _fields(title, message, link, kind):
    return {
        "title": str(title)[:150],
        "message": str(message or ""),
        "link": _clean_link(link),
        "kind": kind if kind in KINDS else "info",
    }


def notify(user, title, message="", link="", kind="info"):
    return Notification.objects.create(user=user, **_fields(title, message, link, kind))


def notify_many(users, title, message="", link="", kind="info"):
    """One notification per user, in a single query. Returns how many were created."""
    fields = _fields(title, message, link, kind)
    created = Notification.objects.bulk_create([Notification(user=u, **fields) for u in users])
    return len(created)


# ---------------------------------------------------------------- rappels automatiques
# Un module qui veut envoyer des rappels (ex. séances de sport du jour) inscrit une fonction
# provider(user) -> nombre de notifications créées, dans son AppConfig.ready() :
#     from notifications.services import register_reminder_provider
#     register_reminder_provider(ma_fonction)
# Elles sont déclenchées quand l'utilisateur ouvre l'application (sans tâche planifiée), au plus
# une fois toutes les 30 minutes par utilisateur. Aucune dépendance de notifications vers les modules.
REMINDER_EVERY_SECONDS = 30 * 60
_reminder_providers = []


def register_reminder_provider(fn):
    if fn not in _reminder_providers:
        _reminder_providers.append(fn)


def run_reminders(user, throttle=True):
    """Lance les rappels de tous les modules pour cet utilisateur. Ne casse jamais l'appelant."""
    if throttle and not cache.add(f"reminders:{user.pk}", 1, REMINDER_EVERY_SECONDS):
        return 0
    created = 0
    for provider in list(_reminder_providers):
        try:
            created += provider(user) or 0
        except Exception:                                     # un rappel raté ne doit pas casser les notifications
            logger.exception("Rappel en échec : %s", getattr(provider, "__name__", provider))
    return created
