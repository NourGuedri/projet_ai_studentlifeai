from django.conf import settings
from django.db import models


class PredictionHistory(models.Model):
    """Historique des prédictions : chaque utilisateur ne voit que les siennes."""

    REGRESSION = "regression"
    CLASSIFICATION = "classification"
    TYPE_CHOICES = [(REGRESSION, "Regression"), (CLASSIFICATION, "Classification")]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="performance_predictions"
    )
    prediction_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    algorithm = models.CharField(max_length=50)
    input_data = models.JSONField()
    result = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["user", "-created_at"])]
        verbose_name_plural = "prediction histories"

    def __str__(self):
        return f"{self.user_id} {self.prediction_type}/{self.algorithm} @ {self.created_at:%Y-%m-%d %H:%M}"
