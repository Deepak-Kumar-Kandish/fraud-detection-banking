from functools import wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.urls import reverse


def approved_user_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            login_url = reverse("userapp:login")
            return redirect_to_login(request.get_full_path(), login_url)
        if request.user.is_staff:
            return redirect("staff:dashboard")
        profile = getattr(request.user, "profile", None)
        if profile and profile.is_approved:
            return view_func(request, *args, **kwargs)
        messages.warning(request, "Your account is not approved for transaction verification.")
        logout(request)
        return redirect("userapp:login")

    return wrapped
