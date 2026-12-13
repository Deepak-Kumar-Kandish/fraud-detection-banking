from django.contrib import admin

from .models import DatasetUpload, ModelEvaluation, Prediction


@admin.register(DatasetUpload)
class DatasetUploadAdmin(admin.ModelAdmin):
    list_display = (
        "original_name",
        "row_count",
        "fraud_count",
        "duplicate_count",
        "uploaded_by",
        "created_at",
    )
    search_fields = ("original_name", "uploaded_by__username")
    readonly_fields = (
        "row_count",
        "fraud_count",
        "genuine_count",
        "duplicate_count",
        "size_bytes",
        "created_at",
    )


@admin.register(ModelEvaluation)
class ModelEvaluationAdmin(admin.ModelAdmin):
    list_display = (
        "dataset",
        "algorithm",
        "f1_score",
        "recall",
        "precision",
        "pr_auc",
        "is_active",
        "trained_at",
    )
    list_filter = ("algorithm", "is_active", "trained_at")
    readonly_fields = ("trained_at",)


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "transaction_type",
        "amount",
        "is_fraud",
        "fraud_probability",
        "created_at",
    )
    list_filter = ("is_fraud", "transaction_type", "created_at")
    search_fields = ("user__email",)
    readonly_fields = ("created_at",)
