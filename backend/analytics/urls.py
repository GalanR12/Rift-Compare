from django.urls import path

from analytics.views import ComparisonView, HealthView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("comparisons/", ComparisonView.as_view(), name="comparison-create"),
]
