from django.contrib import admin

from .models import Session, SportProfile, TrainingPlan

admin.site.register(SportProfile)


@admin.register(TrainingPlan)
class TrainingPlanAdmin(admin.ModelAdmin):
    list_display = ("student", "goal", "level", "sessions_per_week", "minutes_per_session",
                    "predicted_adherence", "high_dropout_risk", "active", "created_at")
    list_filter = ("goal", "level", "active", "high_dropout_risk")


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ("plan", "date", "title", "minutes", "status")
    list_filter = ("status",)
