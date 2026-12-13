from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from adminapp.models import DatasetUpload, ModelEvaluation, Prediction
from adminapp.services import import_dataset_file, train_dataset
from userapp.models import UserProfile

from .helpers import HIGH_RISK_TRANSACTION, ProjectTestCase


class AdminAndPredictionWorkflowTests(ProjectTestCase):
    def setUp(self):
        self.staff = self.create_staff()
        self.user = self.create_user()
        self.other_user = self.create_user("other@example.com")

    def test_staff_routes_are_protected(self):
        target = reverse("staff:dashboard")
        anonymous = self.client.get(target)
        self.assertEqual(anonymous.status_code, 302)
        self.assertIn(reverse("mainapp:admin_login"), anonymous.url)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(target).status_code, 302)

    def test_user_status_changes_require_post_and_safe_redirect(self):
        profile = self.user.profile
        profile.status = UserProfile.Status.PENDING
        profile.save()
        self.client.force_login(self.staff)
        url = reverse("staff:user_status", args=[profile.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        response = self.client.post(
            url, {"status": "approved", "next": "https://malicious.example/"}
        )
        self.assertRedirects(response, reverse("staff:users"))
        profile.refresh_from_db()
        self.assertEqual(profile.status, UserProfile.Status.APPROVED)

    def test_upload_preview_and_private_download(self):
        self.client.force_login(self.staff)
        content = self.write_csv().read_bytes()
        upload = SimpleUploadedFile("transactions.csv", content, content_type="text/csv")
        response = self.client.post(reverse("staff:upload_dataset"), {"file": upload})
        dataset = DatasetUpload.objects.get()
        self.assertRedirects(response, reverse("staff:dataset_detail", args=[dataset.pk]))
        self.assertEqual(dataset.row_count, 300)
        self.assertEqual(dataset.fraud_count, 90)
        self.assertEqual(self.client.get(response.url).status_code, 200)
        with self.assertRaises(ValueError):
            _ = dataset.file.url

        self.client.force_login(self.user)
        self.assertEqual(
            self.client.get(reverse("staff:download_dataset", args=[dataset.pk])).status_code,
            302,
        )
        self.client.force_login(self.staff)
        download = self.client.get(reverse("staff:download_dataset", args=[dataset.pk]))
        self.assertEqual(download.status_code, 200)
        self.assertIn("attachment", download["Content-Disposition"])

    def test_invalid_upload_is_not_stored(self):
        self.client.force_login(self.staff)
        upload = SimpleUploadedFile("transactions.xlsx", b"not a csv")
        response = self.client.post(reverse("staff:upload_dataset"), {"file": upload})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Only CSV files are supported")
        self.assertEqual(DatasetUpload.objects.count(), 0)

    def test_train_predict_monitor_and_ownership_flow(self):
        dataset = import_dataset_file(self.write_csv(), self.staff)
        self.client.force_login(self.staff)
        response = self.client.post(reverse("staff:train", args=[dataset.pk]), {"algorithm": "all"})
        self.assertRedirects(response, f"{reverse('staff:analysis')}?dataset={dataset.pk}")
        evaluations = list(ModelEvaluation.objects.all())
        self.assertEqual(len(evaluations), 3)
        active = ModelEvaluation.objects.get(is_active=True)
        self.assertIn(active, evaluations)
        self.assertGreater(active.f1_score, 0.8)
        self.assertEqual(self.client.get(response.url).status_code, 200)
        self.assertContains(self.client.get(response.url), "Logistic Regression")
        self.assertContains(self.client.get(response.url), "Multinomial Naive Bayes")
        self.assertContains(self.client.get(response.url), "AdaBoost Classifier")

        self.client.force_login(self.user)
        prediction_response = self.client.post(reverse("userapp:predict"), HIGH_RISK_TRANSACTION)
        prediction = Prediction.objects.get()
        self.assertRedirects(prediction_response, reverse("userapp:result", args=[prediction.pk]))
        self.assertTrue(prediction.is_fraud)
        self.assertContains(self.client.get(prediction_response.url), "Flagged")
        self.assertEqual(self.client.get(reverse("userapp:history")).status_code, 200)

        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(prediction_response.url).status_code, 404)

        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse("staff:predictions")).status_code, 200)
        delete = self.client.post(reverse("staff:delete_dataset", args=[dataset.pk]))
        self.assertRedirects(delete, reverse("staff:dataset_detail", args=[dataset.pk]))
        self.assertTrue(DatasetUpload.objects.filter(pk=dataset.pk).exists())

    def test_all_authenticated_templates_render(self):
        dataset = import_dataset_file(self.write_csv(), self.staff)
        train_dataset(dataset, ["logistic_regression"], self.staff)
        self.client.force_login(self.user)
        response = self.client.post(reverse("userapp:predict"), HIGH_RISK_TRANSACTION)
        user_urls = [
            reverse("userapp:dashboard"),
            reverse("userapp:profile"),
            reverse("userapp:predict"),
            reverse("userapp:history"),
            response.url,
        ]
        for url in user_urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.staff)
        staff_urls = [
            reverse("staff:dashboard"),
            reverse("staff:users"),
            reverse("staff:user_detail", args=[self.user.profile.pk]),
            reverse("staff:datasets"),
            reverse("staff:dataset_detail", args=[dataset.pk]),
            reverse("staff:upload_dataset"),
            reverse("staff:models"),
            reverse("staff:analysis"),
            reverse("staff:predictions"),
        ]
        for url in staff_urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
