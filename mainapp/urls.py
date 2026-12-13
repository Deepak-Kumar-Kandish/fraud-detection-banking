from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "mainapp"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("register/", views.user_register, name="register"),
    path("admin-login/", views.admin_login, name="admin_login"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
