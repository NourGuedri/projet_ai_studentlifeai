from django.urls import include, path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register("sessions", views.SessionViewSet, basename="sport-session")

urlpatterns = [
    path("", include(router.urls)),
    path("profile/", views.ProfileView.as_view(), name="sport-profile"),
    path("plan/", views.PlanView.as_view(), name="sport-plan"),
    path("plan/adapt/", views.AdaptView.as_view(), name="sport-adapt"),
    path("agenda/", views.AgendaView.as_view(), name="sport-agenda"),
    path("level/", views.LevelView.as_view(), name="sport-level"),
    path("predict/", views.PredictView.as_view(), name="sport-predict"),
    path("exercises/", views.ExerciseLibraryView.as_view(), name="sport-exercises"),
    path("coach/", views.CoachView.as_view(), name="sport-coach"),
    path("coach/chat/", views.CoachChatView.as_view(), name="sport-coach-chat"),
    path("weights/", views.WeightView.as_view(), name="sport-weights"),
    path("weights/<int:pk>/", views.WeightDetailView.as_view(), name="sport-weight-detail"),
    path("options/", views.OptionsView.as_view(), name="sport-options"),
]
