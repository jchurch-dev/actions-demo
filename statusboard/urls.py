from django.urls import include, path

from checks import views

urlpatterns = [
    path("healthz", views.healthz),
    path("readyz", views.readyz),
    path("api/", include("checks.urls")),
]
