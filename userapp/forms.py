from decimal import Decimal

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction

from adminapp.ml.constants import TRANSACTION_TYPES
from mainapp.forms import StyledFormMixin

from .models import UserProfile

User = get_user_model()


class ProfileForm(StyledFormMixin, forms.ModelForm):
    email = forms.EmailField()

    class Meta:
        model = UserProfile
        fields = ["full_name", "email", "phone", "address", "image"]
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["email"].initial = self.instance.user.email

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        users = User.objects.exclude(pk=self.instance.user_id)
        if (
            users.filter(username__iexact=email).exists()
            or users.filter(email__iexact=email).exists()
        ):
            raise ValidationError("Another account already uses this email address.")
        return email

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and hasattr(image, "size") and image.size > settings.MAX_PROFILE_IMAGE_BYTES:
            raise ValidationError("Profile images must be 2 MB or smaller.")
        return image

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.email = self.cleaned_data["email"]
        user.username = self.cleaned_data["email"]
        user.first_name = profile.full_name[:150]
        if commit:
            with transaction.atomic():
                user.save(update_fields=["email", "username", "first_name"])
                profile.save()
        return profile


class TransactionForm(StyledFormMixin, forms.Form):
    transaction_type = forms.ChoiceField(
        label="Transaction type",
        choices=[(value, value.replace("_", " ").title()) for value in TRANSACTION_TYPES],
    )
    amount = forms.DecimalField(
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
    )
    old_balance_origin = forms.DecimalField(
        label="Origin balance before",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0"),
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
    )
    new_balance_origin = forms.DecimalField(
        label="Origin balance after",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0"),
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
    )
    old_balance_destination = forms.DecimalField(
        label="Destination balance before",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0"),
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
    )
    new_balance_destination = forms.DecimalField(
        label="Destination balance after",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0"),
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
    )
