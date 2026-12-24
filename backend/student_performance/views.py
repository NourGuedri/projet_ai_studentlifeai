"""API Academic Performance. L'authentification JWT vient de la configuration DRF globale du projet
(IsAuthenticated par défaut) ; aucun second système d'authentification n'est créé."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .ml import predict
from .models import PredictionHistory
from .serializers import (ClassificationPredictionRequest, PredictionHistorySerializer,
                          RegressionPredictionRequest)


class _BaseView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        # Dataset/modèle manquant -> 503 avec message explicite
        if isinstance(exc, (services.ResourceNotAvailable, predict.ModelNotTrainedError)):
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return super().handle_exception(exc)


class DatasetSummaryView(_BaseView):
    def get(self, request):
        return Response(services.dataset_summary())


class DatasetVisualizationsView(_BaseView):
    def get(self, request):
        return Response(services.dataset_visualizations())


class RegressionModelsView(_BaseView):
    def get(self, request):
        return Response(services.models_overview("regression"))


class ClassificationModelsView(_BaseView):
    def get(self, request):
        return Response(services.models_overview("classification"))


class CompareView(_BaseView):
    def get(self, request):
        return Response(services.compare_models())


class RegressionPredictView(_BaseView):
    """Utilise le meilleur modèle de régression sélectionné pendant l'entraînement."""

    def post(self, request):
        ser = RegressionPredictionRequest(data=request.data)
        ser.is_valid(raise_exception=True)
        inputs = ser.validated_data["inputs"]
        out = predict.predict_grade(inputs)
        entry = PredictionHistory.objects.create(
            user=request.user, prediction_type=PredictionHistory.REGRESSION, algorithm=out["model_key"],
            input_data=inputs, result={"predicted_grade": out["predicted_grade"]},
        )
        return Response({
            "algorithm": out["model_key"], "algorithm_label": out["model_name"],
            "predicted_grade": out["predicted_grade"], "max_grade": 20, "history_id": entry.id,
        })


class ClassificationPredictView(_BaseView):
    """Utilise le meilleur modèle de classification sélectionné pendant l'entraînement."""

    def post(self, request):
        ser = ClassificationPredictionRequest(data=request.data)
        ser.is_valid(raise_exception=True)
        inputs = ser.validated_data["inputs"]
        out = predict.predict_success(inputs)
        result = {k: v for k, v in out.items() if k in ("prediction", "probability")}
        entry = PredictionHistory.objects.create(
            user=request.user, prediction_type=PredictionHistory.CLASSIFICATION, algorithm=out["model_key"],
            input_data=inputs, result=result,
        )
        return Response({
            "algorithm": out["model_key"], "algorithm_label": out["model_name"], **result,
            "history_id": entry.id,
        })


class HistoryView(_BaseView):
    """Uniquement les prédictions de l'utilisateur connecté. Filtre optionnel : ?type=regression|classification"""

    def get(self, request):
        qs = PredictionHistory.objects.filter(user=request.user)
        ptype = request.query_params.get("type")
        if ptype in (PredictionHistory.REGRESSION, PredictionHistory.CLASSIFICATION):
            qs = qs.filter(prediction_type=ptype)
        return Response(PredictionHistorySerializer(qs[:200], many=True).data)
