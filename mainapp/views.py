from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import AdminAuthenticationForm, RegistrationForm
from .utils import safe_redirect_target


def home(request):
    return render(request, "mainapp/home.html")


def about(request):
    return render(request, "mainapp/about.html")


def contact(request):
    return render(request, "mainapp/contact.html")


def user_register(request):
    if request.user.is_authenticated:
        target = "staff:dashboard" if request.user.is_staff else "userapp:dashboard"
        return redirect(target)
    form = RegistrationForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "Registration complete. A staff member must approve your account before sign-in.",
        )
        return redirect("userapp:login")
    return render(request, "mainapp/register.html", {"form": form})


def admin_login(request):
    if request.user.is_authenticated:
        target = "staff:dashboard" if request.user.is_staff else "userapp:dashboard"
        return redirect(target)
    form = AdminAuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        messages.success(request, "Welcome to the staff dashboard.")
        return redirect(safe_redirect_target(request, "staff:dashboard"))
    return render(
        request,
        "mainapp/admin_login.html",
        {"form": form, "next": request.GET.get("next", "")},
    )
