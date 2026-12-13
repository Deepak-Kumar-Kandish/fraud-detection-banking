from django.urls import path

from . import views

app_name = "userapp"

urlpatterns = [
    path("login/", views.user_login, name="login"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("predict/", views.predict, name="predict"),
    path("predictions/", views.prediction_history, name="history"),
    path("predictions/<int:pk>/", views.result, name="result"),
]
