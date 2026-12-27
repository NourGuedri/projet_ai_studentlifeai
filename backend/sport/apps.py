from django.apps import AppConfig


class SportConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "sport"
    verbose_name = "Planning d'entraînement"

    def ready(self):
        from notifications.services import register_reminder_provider

        from .reminders import send_reminders
        register_reminder_provider(send_reminders)
