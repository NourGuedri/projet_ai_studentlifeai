from django.core.management.base import BaseCommand

from sport.reminders import send_all


class Command(BaseCommand):
    help = ("Envoie les rappels de séances de sport du jour (et le message « séance d'hier manquée ») "
            "à tous les étudiants. À planifier chaque matin ; sans cela, les rappels partent quand l'étudiant "
            "ouvre l'application.")

    def handle(self, *args, **options):
        self.stdout.write(f"{send_all()} rappel(s) envoyé(s).")
