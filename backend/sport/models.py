from django.conf import settings
from django.db import models
from django.utils import timezone

User = settings.AUTH_USER_MODEL

GOALS = [("perte_poids", "Perdre du poids"), ("endurance", "Améliorer l'endurance"),
         ("force", "Gagner en force"), ("bien_etre", "Bien-être et énergie")]
LEVELS = [("debutant", "Débutant"), ("intermediaire", "Intermédiaire"), ("avance", "Avancé")]
EQUIPMENT = [("aucun", "Aucun matériel"), ("halteres", "Haltères / élastiques"), ("salle", "Salle de sport")]
GENDERS = [("female", "Femme"), ("male", "Homme")]


class SportProfile(models.Model):
    """Ce que l'étudiant déclare : objectif, niveau, matériel, temps libre, charge d'études (BF48)."""

    student = models.OneToOneField(User, on_delete=models.CASCADE, related_name="sport_profile")
    goal = models.CharField(max_length=12, choices=GOALS, default="bien_etre")
    level = models.CharField(max_length=14, choices=LEVELS, default="debutant")
    equipment = models.CharField(max_length=8, choices=EQUIPMENT, default="aucun")
    age = models.PositiveSmallIntegerField(default=21)
    study_hours_week = models.PositiveSmallIntegerField(default=25)          # heures d'études par semaine
    sleep_hours = models.FloatField(default=7)                                # heures de sommeil par nuit
    free_minutes_day = models.PositiveSmallIntegerField(default=45)          # temps libre un jour d'entraînement
    # Facultatifs : servent uniquement à estimer les calories (modèle entraîné sur le dataset gym)
    gender = models.CharField(max_length=6, choices=GENDERS, blank=True, default="")
    weight_kg = models.FloatField(null=True, blank=True)
    height_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    # Objectif de poids (facultatif) : « je pèse 77 kg, je veux 67 kg en 9 semaines »
    target_weight_kg = models.FloatField(null=True, blank=True)
    target_weeks = models.PositiveSmallIntegerField(null=True, blank=True)
    target_start = models.DateField(null=True, blank=True)                   # début de l'objectif (posé automatiquement)
    target_start_weight = models.FloatField(null=True, blank=True)           # poids au début de l'objectif (posé automatiquement)
    available_days = models.JSONField(default=list, blank=True)              # 0 = lundi … 6 = dimanche
    # Nombre de jours d'entraînement voulu par semaine (2 à 5). Vide = l'IA choisit.
    days_per_week = models.PositiveSmallIntegerField(null=True, blank=True)
    reminders_enabled = models.BooleanField(default=True)                    # rappels de séance dans les notifications
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profil sportif de {self.student}"


class TrainingPlan(models.Model):
    """Programme de 4 semaines (3 semaines de progression + 1 semaine d'allègement). Un seul est actif."""

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="training_plans")
    goal = models.CharField(max_length=12, choices=GOALS)
    level = models.CharField(max_length=14, choices=LEVELS)
    equipment = models.CharField(max_length=8, choices=EQUIPMENT)
    sessions_per_week = models.PositiveSmallIntegerField()
    minutes_per_session = models.PositiveSmallIntegerField()
    intensity = models.PositiveSmallIntegerField()                          # 1 (très léger) à 5 (très dur)
    weekly_target_min = models.PositiveSmallIntegerField()                  # volume visé par semaine
    # Résultat des modèles ML (vide si la prédiction est indisponible)
    predicted_adherence = models.FloatField(null=True, blank=True)          # % de séances tenues (régression)
    dropout_probability = models.FloatField(null=True, blank=True)          # risque d'abandon (classification)
    high_dropout_risk = models.BooleanField(default=False)
    weekly_kcal = models.PositiveIntegerField(null=True, blank=True)        # calories estimées par semaine
    rationale = models.JSONField(default=list, blank=True)                  # explications affichées à l'étudiant
    start_date = models.DateField()
    weeks = models.PositiveSmallIntegerField(default=4)
    adaptations = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "programme sportif"

    @property
    def weekly_minutes(self):
        return self.sessions_per_week * self.minutes_per_session

    def __str__(self):
        return f"{self.get_goal_display()} — {self.sessions_per_week}×{self.minutes_per_session} min"


class Session(models.Model):
    """Une séance planifiée (BF49) puis suivie : faite ou non (BF50)."""

    STATUS = [("planned", "Prévue"), ("done", "Faite"), ("skipped", "Passée")]

    plan = models.ForeignKey(TrainingPlan, on_delete=models.CASCADE, related_name="sessions")
    date = models.DateField()
    week_index = models.PositiveSmallIntegerField(default=1)
    day_number = models.PositiveSmallIntegerField(default=1)                # « Jour 1 », « Jour 2 »… de la semaine type
    title = models.CharField(max_length=120)
    focus = models.CharField(max_length=30)
    minutes = models.PositiveSmallIntegerField()
    intensity = models.PositiveSmallIntegerField()
    coach_note = models.TextField(blank=True, default="")                   # le mot du coach pour cette séance
    blocks = models.JSONField(default=list)                                 # échauffement, exercices, retour au calme
    calories_estimate = models.PositiveIntegerField(null=True, blank=True)  # kcal estimées (indicatif)
    status = models.CharField(max_length=8, choices=STATUS, default="planned")
    completed_at = models.DateTimeField(null=True, blank=True)
    perceived_effort = models.PositiveSmallIntegerField(null=True, blank=True)   # 1 à 10, ressenti après la séance
    original_minutes = models.PositiveSmallIntegerField(null=True, blank=True)   # si la séance a été raccourcie
    reminder_sent_at = models.DateTimeField(null=True, blank=True)           # rappel « séance aujourd'hui » envoyé
    missed_notice_sent_at = models.DateTimeField(null=True, blank=True)      # message « séance manquée » envoyé
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "id"]
        verbose_name = "séance"

    @property
    def is_missed(self):
        """Séance prévue dont la date est passée sans qu'elle soit faite ni passée volontairement."""
        return self.status == "planned" and self.date < timezone.localdate()

    def __str__(self):
        return f"{self.date} — {self.title}"


class WeightEntry(models.Model):
    """Une pesée de l'étudiant : sert à tracer la courbe de poids et à suivre l'objectif."""

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="weight_entries")
    date = models.DateField()
    weight_kg = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "id"]
        unique_together = [("student", "date")]
        verbose_name = "pesée"

    def __str__(self):
        return f"{self.date} — {self.weight_kg} kg"
