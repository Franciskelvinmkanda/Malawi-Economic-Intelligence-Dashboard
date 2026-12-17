from django.urls import path

from . import views

urlpatterns = [
    path("health/", views.health, name="health"),
    path("v1/sources/", views.public_sources, name="public-sources"),
    path("v1/indicators/", views.public_indicators, name="public-indicators"),
    path("v1/series/", views.public_series, name="public-series"),
    path("v1/observations/", views.public_observations, name="public-observations"),
    path("v1/series/<int:series_id>/latest/", views.latest_observation, name="latest-observation"),
]
