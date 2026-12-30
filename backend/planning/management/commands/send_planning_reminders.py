from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from planning.extras import remind


class Command(BaseCommand):
    help = "Envoie les rappels du planning (à lancer chaque jour)."

    def handle(self, *args, **options):
        for user in get_user_model().objects.filter(is_active=True, role="student"):
            remind(user)
