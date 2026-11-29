from django.urls import path
from .views import health
from .identity import CurrentUserView

urlpatterns = [
    path("health/", health, name="api-health"),
    path("me/", CurrentUserView.as_view(), name="api-current-user"),
]
