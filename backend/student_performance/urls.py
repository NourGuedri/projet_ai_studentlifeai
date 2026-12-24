from django.urls import path

from . import views

urlpatterns = [
    path("dataset/summary/", views.DatasetSummaryView.as_view(), name="sp-dataset-summary"),
    path("dataset/visualizations/", views.DatasetVisualizationsView.as_view(), name="sp-dataset-visualizations"),
    path("models/regression/", views.RegressionModelsView.as_view(), name="sp-models-regression"),
    path("models/classification/", views.ClassificationModelsView.as_view(), name="sp-models-classification"),
    path("predict/regression/", views.RegressionPredictView.as_view(), name="sp-predict-regression"),
    path("predict/classification/", views.ClassificationPredictView.as_view(), name="sp-predict-classification"),
    path("compare/", views.CompareView.as_view(), name="sp-compare"),
    path("history/", views.HistoryView.as_view(), name="sp-history"),
]
