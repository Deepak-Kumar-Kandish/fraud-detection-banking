import logging

from django.contrib import messages
from django.contrib.auth import login as django_login
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from adminapp.models import Prediction
from adminapp.services import active_evaluation
from mainapp.forms import UserAuthenticationForm
from mainapp.utils import safe_redirect_target

from .decorators import approved_user_required
from .forms import ProfileForm, TransactionForm
from .services import create_prediction

logger = logging.getLogger(__name__)


def user_login(request):
    if request.user.is_authenticated:
        target = "staff:dashboard" if request.user.is_staff else "userapp:dashboard"
        return redirect(target)
    form = UserAuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        if user.is_staff:
            form.add_error(None, "Staff accounts must use the staff sign-in page.")
        else:
            profile = getattr(user, "profile", None)
            if profile and profile.is_approved:
                django_login(request, user)
                messages.success(request, f"Welcome back, {profile.full_name}.")
                return redirect(safe_redirect_target(request, "userapp:dashboard"))
            status = profile.get_status_display().lower() if profile else "unavailable"
            form.add_error(None, f"Your account status is {status}. Please contact a staff member.")
    return render(
        request,
        "userapp/login.html",
        {"form": form, "next": request.GET.get("next", "")},
    )


@approved_user_required
def dashboard(request):
    predictions = Prediction.objects.filter(user=request.user)
    stats = predictions.aggregate(
        total=Count("id"),
        flagged=Count("id", filter=Q(is_fraud=True)),
    )
    context = {
        "total_predictions": stats["total"],
        "flagged_predictions": stats["flagged"],
        "genuine_predictions": stats["total"] - stats["flagged"],
        "recent_predictions": predictions.select_related("evaluation")[:5],
        "active_model": active_evaluation(),
    }
    return render(request, "userapp/dashboard.html", context)


@approved_user_required
def profile(request):
    user_profile = request.user.profile
    form = ProfileForm(request.POST or None, request.FILES or None, instance=user_profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been updated.")
        return redirect("userapp:profile")
    return render(request, "userapp/profile.html", {"form": form, "profile": user_profile})


@approved_user_required
def predict(request):
    evaluation = active_evaluation()
    form = TransactionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if evaluation is None:
            form.add_error(None, "No trained model is active yet. Please contact a staff member.")
        else:
            try:
                prediction = create_prediction(request.user, evaluation, form.cleaned_data)
            except (OSError, ValueError):
                logger.exception("Unable to run prediction with evaluation %s", evaluation.pk)
                form.add_error(
                    None, "The active model could not be loaded. Please contact a staff member."
                )
            else:
                return redirect("userapp:result", pk=prediction.pk)
    return render(request, "userapp/predict.html", {"form": form, "active_model": evaluation})


@approved_user_required
def prediction_history(request):
    predictions = Prediction.objects.filter(user=request.user).select_related("evaluation")
    page = Paginator(predictions, 10).get_page(request.GET.get("page"))
    return render(request, "userapp/history.html", {"page_obj": page})


@approved_user_required
def result(request, pk):
    prediction = get_object_or_404(
        Prediction.objects.select_related("evaluation"), pk=pk, user=request.user
    )
    return render(request, "userapp/result.html", {"prediction": prediction})
