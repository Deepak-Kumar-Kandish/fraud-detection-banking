from django.urls import path

from . import views

app_name = "staff"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("users/", views.users, name="users"),
    path("users/<int:pk>/", views.user_detail, name="user_detail"),
    path("users/<int:pk>/status/", views.user_status, name="user_status"),
    path("users/<int:pk>/delete/", views.user_delete, name="user_delete"),
    path("datasets/", views.datasets, name="datasets"),
    path("datasets/upload/", views.upload_dataset, name="upload_dataset"),
    path("datasets/<int:pk>/", views.dataset_detail, name="dataset_detail"),
    path("datasets/<int:pk>/download/", views.download_dataset, name="download_dataset"),
    path("datasets/<int:pk>/delete/", views.delete_dataset, name="delete_dataset"),
    path("datasets/<int:pk>/train/", views.train, name="train"),
    path("models/", views.model_training, name="models"),
    path("models/<int:pk>/activate/", views.activate_model, name="activate_model"),
    path("analysis/", views.analysis, name="analysis"),
    path("predictions/", views.predictions, name="predictions"),
]
