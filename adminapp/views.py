import logging
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from mainapp.utils import safe_redirect_target
from userapp.models import UserProfile

from .decorators import staff_required
from .forms import DatasetUploadForm, TrainingForm
from .ml.constants import ALGORITHM_LABELS, REQUIRED_COLUMNS
from .ml.training import load_artifact
from .ml.validation import DatasetValidationError
from .models import DatasetUpload, ModelEvaluation, Prediction
from .services import (
    active_evaluation,
    create_dataset_record,
    latest_evaluations,
    train_dataset,
)

logger = logging.getLogger(__name__)
METRICS = (
    ("accuracy", "Accuracy"),
    ("precision", "Fraud precision"),
    ("recall", "Fraud recall"),
    ("f1_score", "Fraud F1-score"),
    ("roc_auc", "ROC-AUC"),
    ("pr_auc", "PR-AUC"),
)


def paginate(request, queryset, per_page=10):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


def selected_dataset(request, evaluated_only=False):
    datasets = DatasetUpload.objects.all()
    if evaluated_only:
        datasets = datasets.filter(evaluations__isnull=False).distinct()
    requested = request.GET.get("dataset", "")
    if requested.isdigit():
        return get_object_or_404(datasets, pk=requested)
    return datasets.first()


@staff_required
def dashboard(request):
    user_stats = UserProfile.objects.aggregate(
        total=Count("id"),
        approved=Count("id", filter=Q(status=UserProfile.Status.APPROVED)),
        pending=Count("id", filter=Q(status=UserProfile.Status.PENDING)),
        rejected=Count("id", filter=Q(status=UserProfile.Status.REJECTED)),
    )
    prediction_stats = Prediction.objects.aggregate(
        total=Count("id"), flagged=Count("id", filter=Q(is_fraud=True))
    )
    total = prediction_stats["total"]
    context = {
        "user_stats": user_stats,
        "prediction_total": total,
        "prediction_flagged": prediction_stats["flagged"],
        "prediction_fraud_rate": (prediction_stats["flagged"] / total * 100) if total else 0,
        "dataset_count": DatasetUpload.objects.count(),
        "active_model": active_evaluation(),
        "recent_predictions": Prediction.objects.select_related("user", "evaluation")[:8],
    }
    return render(request, "adminapp/dashboard.html", context)


@staff_required
def users(request):
    selected = request.GET.get("status", "all")
    if selected not in {"all", *UserProfile.Status.values}:
        selected = "all"
    profiles = UserProfile.objects.select_related("user")
    if selected != "all":
        profiles = profiles.filter(status=selected)
    counts = UserProfile.objects.aggregate(
        all=Count("id"),
        approved=Count("id", filter=Q(status=UserProfile.Status.APPROVED)),
        pending=Count("id", filter=Q(status=UserProfile.Status.PENDING)),
        rejected=Count("id", filter=Q(status=UserProfile.Status.REJECTED)),
    )
    return render(
        request,
        "adminapp/users.html",
        {"page_obj": paginate(request, profiles), "selected": selected, "counts": counts},
    )


@staff_required
def user_detail(request, pk):
    profile = get_object_or_404(UserProfile.objects.select_related("user"), pk=pk)
    prediction_count = Prediction.objects.filter(user=profile.user).count()
    return render(
        request,
        "adminapp/user_detail.html",
        {"profile": profile, "prediction_count": prediction_count},
    )


@staff_required
@require_POST
def user_status(request, pk):
    profile = get_object_or_404(UserProfile, pk=pk)
    status = request.POST.get("status")
    if status not in UserProfile.Status.values:
        messages.error(request, "Invalid account status.")
    else:
        profile.status = status
        profile.save(update_fields=["status", "updated_at"])
        messages.success(request, f"{profile.full_name}'s account is now {status}.")
    return redirect(safe_redirect_target(request, "staff:users"))


@staff_required
@require_POST
def user_delete(request, pk):
    profile = get_object_or_404(UserProfile.objects.select_related("user"), pk=pk)
    name = profile.full_name
    profile.user.delete()
    messages.success(request, f"The account for {name} was deleted.")
    return redirect("staff:users")


@staff_required
def datasets(request):
    items = DatasetUpload.objects.annotate(
        evaluation_count=Count("evaluations", distinct=True)
    ).order_by("-created_at")
    return render(request, "adminapp/datasets.html", {"page_obj": paginate(request, items)})


@staff_required
def upload_dataset(request):
    form = DatasetUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        dataset = create_dataset_record(form.cleaned_data["file"], form.summary, request.user)
        upload_message = (
            f"Uploaded {dataset.row_count:,} valid rows; "
            f"removed {dataset.duplicate_count:,} duplicates."
        )
        messages.success(request, upload_message)
        return redirect("staff:dataset_detail", pk=dataset.pk)
    return render(request, "adminapp/upload_dataset.html", {"form": form})


@staff_required
def dataset_detail(request, pk):
    dataset = get_object_or_404(DatasetUpload, pk=pk)
    frame = pd.read_csv(dataset.file.path, nrows=100).loc[:, list(REQUIRED_COLUMNS)]
    preview_rows = []
    for row in frame.itertuples(index=False, name=None):
        formatted = []
        for column, value in zip(REQUIRED_COLUMNS, row, strict=True):
            if pd.isna(value):
                formatted.append("—")
            elif column == "isFraud":
                formatted.append("Fraud" if int(value) else "Genuine")
            elif column == "type":
                formatted.append(str(value))
            else:
                formatted.append(f"{float(value):,.2f}")
        preview_rows.append(formatted)
    context = {
        "dataset": dataset,
        "preview_columns": [
            "Type",
            "Amount",
            "Origin before",
            "Origin after",
            "Dest. before",
            "Dest. after",
            "Label",
        ],
        "preview_rows": preview_rows,
        "evaluations": latest_evaluations(dataset),
        "algorithm_labels": ALGORITHM_LABELS,
    }
    return render(request, "adminapp/dataset_detail.html", context)


@staff_required
def download_dataset(request, pk):
    dataset = get_object_or_404(DatasetUpload, pk=pk)
    return FileResponse(
        dataset.file.open("rb"),
        as_attachment=True,
        filename=Path(dataset.original_name).name,
    )


@staff_required
@require_POST
def delete_dataset(request, pk):
    dataset = get_object_or_404(DatasetUpload, pk=pk)
    try:
        dataset.delete()
    except ProtectedError:
        messages.error(
            request, "This dataset has models used by recorded predictions and cannot be deleted."
        )
        return redirect("staff:dataset_detail", pk=pk)
    messages.success(request, "The dataset and its unused model artifacts were deleted.")
    return redirect("staff:datasets")


@staff_required
def model_training(request):
    dataset = selected_dataset(request)
    latest = {item.algorithm: item for item in latest_evaluations(dataset)}
    cards = [
        {"key": key, "label": label, "evaluation": latest.get(key)}
        for key, label in ALGORITHM_LABELS.items()
    ]
    return render(
        request,
        "adminapp/models.html",
        {
            "dataset": dataset,
            "datasets": DatasetUpload.objects.all()[:100],
            "cards": cards,
        },
    )


@staff_required
@require_POST
def train(request, pk):
    dataset = get_object_or_404(DatasetUpload, pk=pk)
    form = TrainingForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Select a valid training option.")
        return redirect("staff:dataset_detail", pk=pk)
    selected = form.cleaned_data["algorithm"]
    algorithms = list(ALGORITHM_LABELS) if selected == "all" else [selected]
    try:
        evaluations = train_dataset(dataset, algorithms, request.user)
    except DatasetValidationError as exc:
        messages.error(request, str(exc))
    except Exception:
        logger.exception("Model training failed for dataset %s", dataset.pk)
        messages.error(
            request, "Training failed. Check the server log and dataset, then try again."
        )
    else:
        best = max(evaluations, key=lambda item: (item.f1_score, item.pr_auc, item.recall))
        messages.success(
            request,
            f"Training complete. Best run: {best.get_algorithm_display()} "
            f"(F1 {best.f1_score:.2%}, recall {best.recall:.2%}).",
        )
        if selected == "all":
            url = reverse("staff:analysis")
            return redirect(f"{url}?dataset={dataset.pk}")
    url = reverse("staff:models")
    return redirect(f"{url}?dataset={dataset.pk}")


@staff_required
@require_POST
def activate_model(request, pk):
    evaluation = get_object_or_404(ModelEvaluation, pk=pk)
    try:
        load_artifact(settings.MODEL_ARTIFACT_ROOT, evaluation.artifact_name)
    except (OSError, ValueError):
        messages.error(
            request, "This model artifact is missing or incompatible; retrain the model."
        )
    else:
        evaluation.activate()
        messages.success(request, f"{evaluation.get_algorithm_display()} is now active.")
    url = reverse("staff:analysis")
    return redirect(f"{url}?dataset={evaluation.dataset_id}")


@staff_required
def analysis(request):
    dataset = selected_dataset(request, evaluated_only=True)
    evaluations = latest_evaluations(dataset)
    metric_rows = [
        {
            "label": label,
            "values": [
                {
                    "raw": getattr(evaluation, key),
                    "percent": round(getattr(evaluation, key) * 100, 2),
                }
                for evaluation in evaluations
            ],
        }
        for key, label in METRICS
    ]
    return render(
        request,
        "adminapp/analysis.html",
        {
            "dataset": dataset,
            "datasets": DatasetUpload.objects.filter(evaluations__isnull=False).distinct()[:100],
            "evaluations": evaluations,
            "metric_rows": metric_rows,
        },
    )


@staff_required
def predictions(request):
    selected = request.GET.get("result", "all")
    items = Prediction.objects.select_related("user", "evaluation")
    if selected == "fraud":
        items = items.filter(is_fraud=True)
    elif selected == "genuine":
        items = items.filter(is_fraud=False)
    else:
        selected = "all"
    return render(
        request,
        "adminapp/predictions.html",
        {"page_obj": paginate(request, items, 15), "selected": selected},
    )
