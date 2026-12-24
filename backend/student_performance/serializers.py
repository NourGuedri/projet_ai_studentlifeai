from rest_framework import serializers

from .fields import features_for, validate_inputs
from .models import PredictionHistory


class _BasePredictionRequest(serializers.Serializer):
    """Corps attendu : {"inputs": {"G1": 12, ...}}. Le modèle utilisé est celui sélectionné à l'entraînement."""

    task = None  # défini par les sous-classes
    inputs = serializers.DictField()

    def validate(self, attrs):
        clean, errors = validate_inputs(features_for(self.task), attrs["inputs"])
        if errors:
            raise serializers.ValidationError({"inputs": errors})
        attrs["inputs"] = clean
        return attrs


class RegressionPredictionRequest(_BasePredictionRequest):
    task = "regression"


class ClassificationPredictionRequest(_BasePredictionRequest):
    task = "classification"


class PredictionHistorySerializer(serializers.ModelSerializer):
    prediction_type_display = serializers.CharField(source="get_prediction_type_display", read_only=True)

    class Meta:
        model = PredictionHistory
        fields = ["id", "prediction_type", "prediction_type_display", "algorithm",
                  "input_data", "result", "created_at"]
        read_only_fields = fields
