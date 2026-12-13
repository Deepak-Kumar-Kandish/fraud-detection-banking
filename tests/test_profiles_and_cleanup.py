from io import BytesIO
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image

from adminapp.models import DatasetUpload, ModelEvaluation, Prediction
from adminapp.services import import_dataset_file, train_dataset
from adminapp.templatetags.ml_extras import percent

from .helpers import HIGH_RISK_TRANSACTION, ProjectTestCase


class ProfileAndCleanupTests(ProjectTestCase):
    def setUp(self):
        self.user = self.create_user()
        self.other = self.create_user("other@example.com")
        self.staff = self.create_staff()

    def valid_image(self, extra_bytes=0):
        buffer = BytesIO()
        Image.new("RGB", (24, 24), "#2563eb").save(buffer, format="PNG")
        return SimpleUploadedFile(
            "avatar.png",
            buffer.getvalue() + (b"\0" * extra_bytes),
            content_type="image/png",
        )

    def test_profile_update_image_validation_and_duplicate_email(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("userapp:profile"),
            {
                "full_name": "Updated Customer",
                "email": "updated@example.com",
                "phone": "+91 9988776655",
                "address": "Secunderabad",
                "image": self.valid_image(),
            },
        )
        self.assertRedirects(response, reverse("userapp:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "updated@example.com")
        self.assertEqual(self.user.profile.full_name, "Updated Customer")
        self.assertTrue(self.user.profile.image.name.startswith("profiles/"))

        response = self.client.post(
            reverse("userapp:profile"),
            {
                "full_name": "Updated Customer",
                "email": self.other.email,
                "phone": "+91 9988776655",
                "address": "Secunderabad",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Another account already uses this email")

        response = self.client.post(
            reverse("userapp:profile"),
            {
                "full_name": "Updated Customer",
                "email": "updated@example.com",
                "phone": "+91 9988776655",
                "address": "Secunderabad",
                "image": self.valid_image(extra_bytes=2 * 1024 * 1024 + 1),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "2 MB or smaller")

    @override_settings(MAX_DATASET_BYTES=1024 * 1024)
    def test_dataset_size_limit_and_percent_filter_fallback(self):
        form_response = self.client.post(
            reverse("mainapp:register"),
            {
                "full_name": "Large Avatar",
                "email": "avatar@example.com",
                "phone": "+91 9876543210",
                "password1": "Banking!Pass2026",
                "password2": "Banking!Pass2026",
                "image": self.valid_image(extra_bytes=2 * 1024 * 1024 + 1),
            },
        )
        self.assertContains(form_response, "2 MB or smaller")
        self.client.force_login(self.staff)
        upload = SimpleUploadedFile("large.csv", b"x" * (1024 * 1024 + 1), content_type="text/csv")
        response = self.client.post(reverse("staff:upload_dataset"), {"file": upload})
        self.assertContains(response, "1 MB or smaller")
        self.assertEqual(percent("not-a-number"), "—")

    def test_staff_is_redirected_from_user_portal(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("userapp:dashboard"))
        self.assertRedirects(response, reverse("staff:dashboard"))

    def test_artifact_cleanup_and_model_string_representations(self):
        dataset = import_dataset_file(self.write_csv(), self.staff)
        first = train_dataset(dataset, ["logistic_regression"], self.staff)[0]
        first_path = self.temp_root / "artifacts" / first.artifact_name
        self.assertTrue(first_path.exists())
        self.assertIn("Logistic Regression", str(first))
        first.delete()
        self.assertFalse(first_path.exists())

        train_dataset(dataset, ["multinomial_nb"], self.staff)
        self.client.force_login(self.user)
        self.client.post(reverse("userapp:predict"), HIGH_RISK_TRANSACTION)
        prediction = Prediction.objects.get()
        self.assertIn("TRANSFER", str(prediction))
        self.client.force_login(self.staff)
        blocked = self.client.post(reverse("staff:delete_dataset", args=[dataset.pk]))
        self.assertRedirects(blocked, reverse("staff:dataset_detail", args=[dataset.pk]))

        Prediction.objects.all().delete()
        dataset_path = dataset.file.path
        remaining_artifacts = list(ModelEvaluation.objects.values_list("artifact_name", flat=True))
        self.assertEqual(str(dataset), dataset.original_name)
        dataset.delete()
        self.assertFalse(DatasetUpload.objects.filter(pk=dataset.pk).exists())
        self.assertFalse(Path(dataset_path).exists())
        for name in remaining_artifacts:
            self.assertFalse((self.temp_root / "artifacts" / name).exists())
