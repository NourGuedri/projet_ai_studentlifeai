from django.contrib import admin

from .models import PredictionHistory


@admin.register(PredictionHistory)
class PredictionHistoryAdmin(admin.ModelAdmin):
    list_display = ("user", "prediction_type", "algorithm", "created_at")
    list_filter = ("prediction_type", "algorithm")
