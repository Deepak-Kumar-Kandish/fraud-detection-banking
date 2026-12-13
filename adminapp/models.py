import uuid
from pathlib import Path

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from .ml.constants import (
    ADABOOST,
    LOGISTIC_REGRESSION,
    MULTINOMIAL_NB,
    TRANSACTION_TYPES,
)
from .storage import private_dataset_storage


def dataset_upload_path(instance, filename):
    del instance, filename
    return f"datasets/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.csv"


class DatasetUpload(models.Model):
    file = models.FileField(storage=private_dataset_storage, upload_to=dataset_upload_path)
    original_name = models.CharField(max_length=255)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dataset_uploads",
    )
    row_count = models.PositiveIntegerField()
    fraud_count = models.PositiveIntegerField()
    genuine_count = models.PositiveIntegerField()
    duplicate_count = models.PositiveIntegerField(default=0)
    size_bytes = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.original_name

    @property
    def fraud_rate(self):
        return self.fraud_count / self.row_count if self.row_count else 0.0

    def delete(self, using=None, keep_parents=False):
        artifact_names = list(self.evaluations.values_list("artifact_name", flat=True))
        storage, file_name = self.file.storage, self.file.name
        result = super().delete(using=using, keep_parents=keep_parents)
        if file_name:
            storage.delete(file_name)
        root = Path(settings.MODEL_ARTIFACT_ROOT).resolve()
        for name in artifact_names:
            if Path(name).name == name:
                (root / name).unlink(missing_ok=True)
        return result


class ModelEvaluation(models.Model):
    class Algorithm(models.TextChoices):
        LOGISTIC_REGRESSION = LOGISTIC_REGRESSION, "Logistic Regression"
        MULTINOMIAL_NB = MULTINOMIAL_NB, "Multinomial Naive Bayes"
        ADABOOST = ADABOOST, "AdaBoost Classifier"

    dataset = models.ForeignKey(DatasetUpload, on_delete=models.CASCADE, related_name="evaluations")
    algorithm = models.CharField(max_length=32, choices=Algorithm.choices, db_index=True)
    accuracy = models.FloatField()
    precision = models.FloatField()
    recall = models.FloatField()
    f1_score = models.FloatField()
    roc_auc = models.FloatField()
    pr_auc = models.FloatField()
    true_negative = models.PositiveIntegerField()
    false_positive = models.PositiveIntegerField()
    false_negative = models.PositiveIntegerField()
    true_positive = models.PositiveIntegerField()
    train_rows = models.PositiveIntegerField()
    test_rows = models.PositiveIntegerField()
    threshold = models.FloatField(default=0.5)
    artifact_name = models.CharField(max_length=120, unique=True)
    is_active = models.BooleanField(default=False, db_index=True)
    trained_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="model_evaluations",
    )
    trained_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-trained_at"]
        indexes = [models.Index(fields=["dataset", "algorithm", "-trained_at"])]

    def __str__(self):
        return f"{self.get_algorithm_display()} · {self.dataset.original_name}"

    def activate(self):
        with transaction.atomic():
            ModelEvaluation.objects.select_for_update().filter(is_active=True).update(
                is_active=False
            )
            self.is_active = True
            self.save(update_fields=["is_active"])

    def delete(self, using=None, keep_parents=False):
        artifact_name = self.artifact_name
        result = super().delete(using=using, keep_parents=keep_parents)
        root = Path(settings.MODEL_ARTIFACT_ROOT).resolve()
        if Path(artifact_name).name == artifact_name:
            (root / artifact_name).unlink(missing_ok=True)
        return result


class Prediction(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="predictions"
    )
    evaluation = models.ForeignKey(
        ModelEvaluation, on_delete=models.PROTECT, related_name="predictions"
    )
    transaction_type = models.CharField(
        max_length=16,
        choices=[(value, value.replace("_", " ").title()) for value in TRANSACTION_TYPES],
    )
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    old_balance_origin = models.DecimalField(max_digits=18, decimal_places=2)
    new_balance_origin = models.DecimalField(max_digits=18, decimal_places=2)
    old_balance_destination = models.DecimalField(max_digits=18, decimal_places=2)
    new_balance_destination = models.DecimalField(max_digits=18, decimal_places=2)
    is_fraud = models.BooleanField(db_index=True)
    fraud_probability = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        label = "Fraudulent" if self.is_fraud else "Genuine"
        return f"{label} · {self.transaction_type} · {self.amount}"
