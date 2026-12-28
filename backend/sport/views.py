from datetime import timedelta

from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import mixins, viewsets

from . import coach, content, planner, predictor, services, weightgoal
from .models import EQUIPMENT, GENDERS, GOALS, LEVELS, Session, SportProfile, TrainingPlan, WeightEntry
from .serializers import (AdaptSerializer, CompleteSerializer, LevelSerializer, MoveSerializer, PlanSerializer,
                          PredictSerializer, ProfileSerializer, SessionSerializer, ShortenSerializer)

DAYS = [(0, "Lundi"), (1, "Mardi"), (2, "Mercredi"), (3, "Jeudi"), (4, "Vendredi"), (5, "Samedi"), (6, "Dimanche")]


def active_plan(user):
    return TrainingPlan.objects.filter(student=user, active=True).first()


def plan_payload(plan):
    if plan is None:
        return None
    data = PlanSerializer(plan).data
    data["sessions"] = SessionSerializer(plan.sessions.all(), many=True).data
    data["progress"] = services.progress(plan)
    data["weight_goal"] = weightgoal.load_goal(plan.student)
    return data


class ProfileView(APIView):
    """Profil sportif de l'étudiant (objectif, niveau, matériel, temps libre, charge d'études)."""

    def get(self, request):
        profile = SportProfile.objects.filter(student=request.user).first()
        return Response(ProfileSerializer(profile).data if profile else None)

    def put(self, request):
        profile = SportProfile.objects.filter(student=request.user).first()
        ser = ProfileSerializer(profile, data=request.data, partial=profile is not None)
        ser.is_valid(raise_exception=True)
        services.save_profile(request.user, ser.validated_data)
        return Response(ProfileSerializer(SportProfile.objects.get(student=request.user)).data)


class PlanView(APIView):
    """GET : programme actif avec ses séances et le suivi. POST : génère un nouveau programme (BF48)."""

    def get(self, request):
        return Response(plan_payload(active_plan(request.user)))

    def post(self, request):
        existing = SportProfile.objects.filter(student=request.user).first()
        ser = ProfileSerializer(existing, data=request.data, partial=existing is not None)
        ser.is_valid(raise_exception=True)
        if existing is None and set(ser.validated_data) < {"goal", "level", "equipment"}:
            return Response({"detail": "Renseignez votre profil sportif."}, status=status.HTTP_400_BAD_REQUEST)
        plan = services.create_plan(request.user, ser.validated_data)
        return Response(plan_payload(plan), status=status.HTTP_201_CREATED)


class AdaptView(APIView):
    """Manque de temps : allège les séances restantes (BF49)."""

    def post(self, request):
        plan = active_plan(request.user)
        if plan is None:
            return Response({"detail": "Aucun programme actif."}, status=status.HTTP_404_NOT_FOUND)
        ser = AdaptSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        plan = services.adapt_plan(plan, ser.validated_data.get("free_minutes_day"),
                                   ser.validated_data.get("available_days"))
        return Response(plan_payload(plan))


class SessionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Séances de l'étudiant. Actions : complete, skip, shorten, move (BF49 et BF50)."""

    serializer_class = SessionSerializer

    def get_queryset(self):
        return Session.objects.filter(plan__student=self.request.user)

    def _own(self):
        return get_object_or_404(self.get_queryset(), pk=self.kwargs["pk"])

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        ser = CompleteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        s = services.complete(self._own(), ser.validated_data.get("perceived_effort"))
        return Response(SessionSerializer(s).data)

    @action(detail=True, methods=["post"])
    def skip(self, request, pk=None):
        return Response(SessionSerializer(services.skip(self._own())).data)

    @action(detail=True, methods=["post"])
    def shorten(self, request, pk=None):
        session = self._own()
        ser = ShortenSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        minutes = ser.validated_data["minutes"]
        if session.status != "planned":
            return Response({"detail": "Seule une séance prévue peut être raccourcie."}, status=status.HTTP_400_BAD_REQUEST)
        if minutes >= session.minutes:
            return Response({"detail": "La nouvelle durée doit être plus courte que la séance actuelle."},
                            status=status.HTTP_400_BAD_REQUEST)
        return Response(SessionSerializer(services.shorten(session, max(minutes, planner.MIN_SESSION))).data)

    @action(detail=True, methods=["post"])
    def move(self, request, pk=None):
        session = self._own()
        ser = MoveSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        if session.status != "planned":
            return Response({"detail": "Seule une séance prévue peut être déplacée."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(SessionSerializer(services.move(session, ser.validated_data["date"])).data)


class AgendaView(APIView):
    """Séances au format neutre pour le planning général (BF49). ?from=AAAA-MM-JJ&to=AAAA-MM-JJ"""

    def get(self, request):
        from django.utils.dateparse import parse_date
        start = parse_date(request.query_params.get("from", "") or "") or planner.today()
        end = parse_date(request.query_params.get("to", "") or "") or start + timedelta(days=14)
        return Response(services.agenda(request.user, start, end))


class PredictView(APIView):
    """Simule un programme sans rien enregistrer : adhérence prévue et risque d'abandon."""

    def post(self, request):
        ser = PredictSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            return Response(predictor.predict_one(ser.validated_data))
        except predictor.PredictorUnavailable as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class LevelView(APIView):
    """Estime le niveau (débutant / intermédiaire / avancé) d'après les habitudes actuelles."""

    def post(self, request):
        ser = LevelSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            return Response(predictor.suggest_level(**ser.validated_data))
        except predictor.PredictorUnavailable as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class OptionsView(APIView):
    """Listes de choix pour le formulaire + fiche des modèles ML."""

    def get(self, request):
        return Response({
            "goals": [{"value": v, "label": l} for v, l in GOALS],
            "levels": [{"value": v, "label": l} for v, l in LEVELS],
            "equipment": [{"value": v, "label": l} for v, l in EQUIPMENT],
            "days": [{"value": v, "label": l} for v, l in DAYS],
            "genders": [{"value": v, "label": l} for v, l in GENDERS],
            "notice": content.NOTICE,
            "model": predictor.model_card(),
        })


class ExerciseLibraryView(APIView):
    """Bibliothèque d'exercices : animation, muscles, conseils et lien vidéo."""

    def get(self, request):
        usage = {}
        for (focus, equipment), keys in content.STRENGTH.items():
            for key in keys:
                entry = usage.setdefault(key, {"equipment": set(), "focus": set()})
                entry["equipment"].add(equipment)
                entry["focus"].add(focus)
        order = ["aucun", "halteres", "salle"]
        exercises = []
        for key, ex in content.EX.items():
            u = usage.get(key, {"equipment": {"aucun"}, "focus": set()})
            exercises.append({"key": key, "name": ex["name"], "tip": ex["tip"], "easier": ex["easier"],
                              "harder": ex["harder"], "hold": ex["hold"], "motion": ex["motion"],
                              "muscles": ex["muscles"], "equipment": [e for e in order if e in u["equipment"]],
                              "focus": sorted(u["focus"]), "video": ex["video"], "category": "force"})
        for m in content.mobility_exercises():
            exercises.append({**m, "equipment": ["aucun"], "focus": ["mobilite"], "category": "mobilite"})
        muscles = sorted({m for e in exercises for m in e["muscles"]})
        return Response({"motions": content.MOTIONS, "muscles": muscles, "exercises": exercises})


class HistoryItemSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=["user", "coach"])
    text = serializers.CharField(allow_blank=True, max_length=None)


class CoachChatSerializer(serializers.Serializer):
    message = serializers.CharField(min_length=1, max_length=600)
    history = HistoryItemSerializer(many=True, required=False, max_length=100)


class CoachView(APIView):
    """Message du jour du coach, objectif et badges."""

    def get(self, request):
        return Response(coach.brief(request.user))


class CoachChatView(APIView):
    """Chat avec le coach (Gemini si configuré, sinon coach à règles)."""

    def post(self, request):
        ser = CoachChatSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        return Response(coach.chat(request.user, ser.validated_data["message"], ser.validated_data.get("history")))


def weights_payload(user):
    entries = WeightEntry.objects.filter(student=user)
    return {"entries": [{"id": e.id, "date": e.date.isoformat(), "weight_kg": e.weight_kg} for e in entries],
            "goal": weightgoal.load_goal(user)}


class WeightView(APIView):
    """Pesées de l'étudiant (courbe de poids) et suivi de l'objectif de poids."""

    def get(self, request):
        return Response(weights_payload(request.user))

    def post(self, request):
        from .serializers import WeightSerializer
        ser = WeightSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        day = ser.validated_data.get("date") or planner.today()
        weight = ser.validated_data["weight_kg"]
        WeightEntry.objects.update_or_create(student=request.user, date=day, defaults={"weight_kg": weight})
        profile = SportProfile.objects.filter(student=request.user).first()
        latest = WeightEntry.objects.filter(student=request.user).order_by("-date").first()
        if profile is not None and latest is not None and latest.date == day:    # la pesée la plus récente = poids actuel
            profile.weight_kg = weight
            profile.save(update_fields=["weight_kg"])
        return Response(weights_payload(request.user), status=status.HTTP_201_CREATED)


class WeightDetailView(APIView):
    def delete(self, request, pk):
        get_object_or_404(WeightEntry, pk=pk, student=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
