from datetime import timedelta

from rest_framework import serializers

from .models import EQUIPMENT, GOALS, LEVELS, Session, SportProfile, TrainingPlan


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = SportProfile
        fields = ["goal", "level", "equipment", "age", "study_hours_week", "sleep_hours",
                  "free_minutes_day", "available_days", "gender", "weight_kg", "height_cm", "days_per_week", "reminders_enabled",
                  "target_weight_kg", "target_weeks", "target_start", "target_start_weight"]
        read_only_fields = ["target_start", "target_start_weight"]
        extra_kwargs = {
            "target_weight_kg": {"required": False, "allow_null": True, "min_value": 35, "max_value": 200},
            "target_weeks": {"required": False, "allow_null": True, "min_value": 2, "max_value": 52},
            "reminders_enabled": {"required": False},
            "days_per_week": {"required": False, "allow_null": True, "min_value": 2, "max_value": 5},
            "gender": {"required": False},
            "weight_kg": {"required": False, "allow_null": True, "min_value": 30, "max_value": 200},
            "height_cm": {"required": False, "allow_null": True, "min_value": 130, "max_value": 220},
            "age": {"min_value": 16, "max_value": 40},
            "study_hours_week": {"min_value": 0, "max_value": 70},
            "sleep_hours": {"min_value": 3, "max_value": 12},
            "free_minutes_day": {"min_value": 15, "max_value": 240},
        }

    def validate(self, attrs):
        if attrs.get("target_weight_kg") is not None:
            current = attrs["weight_kg"] if "weight_kg" in attrs else getattr(self.instance, "weight_kg", None)
            if current is None:
                raise serializers.ValidationError({"weight_kg": "Indiquez votre poids actuel pour fixer un objectif de poids."})
        return attrs

    def validate_available_days(self, value):
        if not isinstance(value, list) or any(not isinstance(d, int) or not 0 <= d <= 6 for d in value):
            raise serializers.ValidationError("Liste de jours invalide (0 = lundi … 6 = dimanche).")
        days = sorted(set(value))
        if days and len(days) < 2:
            raise serializers.ValidationError("Choisissez au moins 2 jours d'entraînement possibles.")
        return days


class PlanSerializer(serializers.ModelSerializer):
    weekly_minutes = serializers.IntegerField(read_only=True)
    goal_label = serializers.CharField(source="get_goal_display", read_only=True)
    level_label = serializers.CharField(source="get_level_display", read_only=True)
    week_template = serializers.SerializerMethodField()

    def get_week_template(self, plan):
        """La semaine type : un titre par jour d'entraînement (Jour 1 : Haut du corps, …)."""
        from . import content
        return [{"day": i + 1, "focus": f, "title": content.FOCUS_TITLES[f]}
                for i, f in enumerate(content.week_split(plan.goal, plan.sessions_per_week))]

    class Meta:
        model = TrainingPlan
        fields = ["id", "goal", "goal_label", "level", "level_label", "equipment", "sessions_per_week",
                  "minutes_per_session", "intensity", "weekly_minutes", "weekly_target_min", "weekly_kcal",
                  "predicted_adherence", "dropout_probability", "high_dropout_risk", "rationale",
                  "start_date", "weeks", "adaptations", "week_template", "created_at"]


class SessionSerializer(serializers.ModelSerializer):
    is_missed = serializers.BooleanField(read_only=True)

    class Meta:
        model = Session
        fields = ["id", "date", "week_index", "day_number", "title", "focus", "coach_note", "minutes", "intensity", "blocks", "calories_estimate", "status",
                  "is_missed", "completed_at", "perceived_effort", "original_minutes"]


class PredictSerializer(serializers.Serializer):
    """Simulation « et si ? » : ce programme, avec ce profil, serait-il tenable ?"""
    goal = serializers.ChoiceField(choices=[g for g, _ in GOALS])
    level = serializers.ChoiceField(choices=[g for g, _ in LEVELS])
    equipment = serializers.ChoiceField(choices=[g for g, _ in EQUIPMENT])
    age = serializers.IntegerField(min_value=16, max_value=40)
    study_hours_week = serializers.IntegerField(min_value=0, max_value=70)
    sleep_hours = serializers.FloatField(min_value=3, max_value=12)
    free_minutes_day = serializers.IntegerField(min_value=15, max_value=240)
    sessions_per_week = serializers.IntegerField(min_value=1, max_value=7)
    minutes_per_session = serializers.IntegerField(min_value=10, max_value=120)
    intensity = serializers.IntegerField(min_value=1, max_value=5)


class AdaptSerializer(serializers.Serializer):
    free_minutes_day = serializers.IntegerField(min_value=15, max_value=240, required=False)
    available_days = serializers.ListField(child=serializers.IntegerField(min_value=0, max_value=6),
                                           required=False, min_length=2)


class CompleteSerializer(serializers.Serializer):
    perceived_effort = serializers.IntegerField(min_value=1, max_value=10, required=False, allow_null=True)


class ShortenSerializer(serializers.Serializer):
    minutes = serializers.IntegerField(min_value=10, max_value=120)


class MoveSerializer(serializers.Serializer):
    date = serializers.DateField()

    def validate_date(self, value):
        from . import planner
        today = planner.today()
        if value < today or value > today + timedelta(days=60):
            raise serializers.ValidationError("Choisissez une date à venir (dans les 60 prochains jours).")
        return value


class LevelSerializer(serializers.Serializer):
    """Habitudes actuelles de l'étudiant pour estimer son niveau."""
    gender = serializers.ChoiceField(choices=["female", "male"])
    age = serializers.IntegerField(min_value=16, max_value=40)
    weight_kg = serializers.FloatField(min_value=30, max_value=200)
    height_cm = serializers.IntegerField(min_value=130, max_value=220)
    usual_sessions_week = serializers.IntegerField(min_value=0, max_value=7)
    usual_minutes = serializers.IntegerField(min_value=0, max_value=240)


class WeightSerializer(serializers.Serializer):
    weight_kg = serializers.FloatField(min_value=30, max_value=250)
    date = serializers.DateField(required=False)

    def validate_date(self, value):
        from . import planner
        if value > planner.today():
            raise serializers.ValidationError("La date ne peut pas être dans le futur.")
        if value.year < 2020:
            raise serializers.ValidationError("Date trop ancienne.")
        return value
