from django.urls import path

from analytics.views import ComparisonView, HealthView, TeamImpactView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("comparisons/", ComparisonView.as_view(), name="comparison-create"),
    path("team-impact/", TeamImpactView.as_view(), name="team-impact"),
]
