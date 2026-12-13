from pathlib import Path

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError

from mainapp.forms import StyledFormMixin

from .ml.validation import DatasetValidationError, load_dataset
from .models import ModelEvaluation


class DatasetUploadForm(StyledFormMixin, forms.Form):
    file = forms.FileField(
        label="Transaction CSV file",
        help_text=(
            "Required columns: type, amount, oldbalanceOrg, newbalanceOrig, "
            "oldbalanceDest, newbalanceDest, isFraud. Maximum size: 25 MB."
        ),
        widget=forms.FileInput(attrs={"accept": ".csv,text/csv"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.summary = None
        limit_mb = settings.MAX_DATASET_BYTES // (1024 * 1024)
        self.fields["file"].help_text = (
            "Required columns: type, amount, oldbalanceOrg, newbalanceOrig, "
            "oldbalanceDest, newbalanceDest, isFraud. "
            f"Maximum size: {limit_mb} MB."
        )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        if Path(uploaded.name).suffix.lower() != ".csv":
            raise ValidationError("Only CSV files are supported.")
        if not uploaded.size:
            raise ValidationError("The uploaded file is empty.")
        if uploaded.size > settings.MAX_DATASET_BYTES:
            limit_mb = settings.MAX_DATASET_BYTES // (1024 * 1024)
            raise ValidationError(f"Dataset files must be {limit_mb} MB or smaller.")
        try:
            uploaded.seek(0)
            _, self.summary = load_dataset(uploaded)
        except DatasetValidationError as exc:
            raise ValidationError(str(exc)) from exc
        finally:
            uploaded.seek(0)
        return uploaded


class TrainingForm(forms.Form):
    algorithm = forms.ChoiceField(
        choices=[("all", "Train and compare all three models"), *ModelEvaluation.Algorithm.choices]
    )
