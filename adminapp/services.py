from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.db import transaction

from .ml.constants import ALGORITHM_LABELS
from .ml.training import save_artifact, select_best_result, train_models
from .ml.validation import load_dataset
from .models import DatasetUpload, ModelEvaluation


def create_dataset_record(uploaded_file, summary, user=None):
    return DatasetUpload.objects.create(
        file=uploaded_file,
        original_name=Path(uploaded_file.name).name[:255],
        uploaded_by=user if user and user.is_authenticated else None,
        row_count=summary.row_count,
        fraud_count=summary.fraud_count,
        genuine_count=summary.genuine_count,
        duplicate_count=summary.duplicate_count,
        size_bytes=getattr(uploaded_file, "size", 0) or 0,
    )


def import_dataset_file(path, user=None):
    source = Path(path)
    with source.open("rb") as handle:
        _, summary = load_dataset(handle)
    with source.open("rb") as handle:
        uploaded = File(handle, name=source.name)
        return create_dataset_record(uploaded, summary, user)


def train_dataset(dataset, algorithms=None, user=None):
    frame, summary = load_dataset(dataset.file.path)
    DatasetUpload.objects.filter(pk=dataset.pk).update(
        row_count=summary.row_count,
        fraud_count=summary.fraud_count,
        genuine_count=summary.genuine_count,
        duplicate_count=summary.duplicate_count,
    )
    results = train_models(
        frame,
        algorithms=algorithms,
        threshold=settings.FRAUD_THRESHOLD,
    )
    evaluations = []
    artifact_names = []
    try:
        with transaction.atomic():
            for result in results:
                artifact_name = save_artifact(
                    result, settings.MODEL_ARTIFACT_ROOT, settings.FRAUD_THRESHOLD
                )
                artifact_names.append(artifact_name)
                evaluation = ModelEvaluation.objects.create(
                    dataset=dataset,
                    algorithm=result.algorithm,
                    accuracy=result.metrics["accuracy"],
                    precision=result.metrics["precision"],
                    recall=result.metrics["recall"],
                    f1_score=result.metrics["f1_score"],
                    roc_auc=result.metrics["roc_auc"],
                    pr_auc=result.metrics["pr_auc"],
                    true_negative=result.confusion["tn"],
                    false_positive=result.confusion["fp"],
                    false_negative=result.confusion["fn"],
                    true_positive=result.confusion["tp"],
                    train_rows=result.train_rows,
                    test_rows=result.test_rows,
                    threshold=settings.FRAUD_THRESHOLD,
                    artifact_name=artifact_name,
                    trained_by=user if user and user.is_authenticated else None,
                )
                evaluations.append(evaluation)
    except Exception:
        root = Path(settings.MODEL_ARTIFACT_ROOT)
        for name in artifact_names:
            (root / name).unlink(missing_ok=True)
        raise

    if len(results) > 1 or not ModelEvaluation.objects.filter(is_active=True).exists():
        best = select_best_result(results)
        best_evaluation = next(item for item in evaluations if item.algorithm == best.algorithm)
        best_evaluation.activate()
    return evaluations


def latest_evaluations(dataset):
    latest = {}
    if dataset:
        for evaluation in dataset.evaluations.all():
            latest.setdefault(evaluation.algorithm, evaluation)
    return [latest[key] for key in ALGORITHM_LABELS if key in latest]


def active_evaluation():
    return ModelEvaluation.objects.select_related("dataset").filter(is_active=True).first()
