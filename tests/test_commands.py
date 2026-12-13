import json
from io import StringIO

from django.contrib.auth import authenticate, get_user_model
from django.core.management import CommandError, call_command

from adminapp.models import DatasetUpload, ModelEvaluation
from userapp.models import UserProfile

from .helpers import ProjectTestCase

User = get_user_model()


class ManagementCommandTests(ProjectTestCase):
    def test_evaluate_models_writes_reproducible_report(self):
        source = self.write_csv()
        destination = self.temp_root / "reports" / "metrics.json"
        output = StringIO()
        call_command(
            "evaluate_models",
            str(source),
            output=str(destination),
            stdout=output,
        )
        report = json.loads(destination.read_text(encoding="utf-8"))
        self.assertEqual(report["source_rows"], 300)
        self.assertEqual(report["clean_rows"], 300)
        self.assertEqual(report["duplicates_removed"], 0)
        self.assertEqual(len(report["sha256"]), 64)
        self.assertEqual(len(report["models"]), 3)
        self.assertEqual(sum(report["transaction_types"].values()), 300)
        algorithms = {"logistic_regression", "multinomial_nb", "adaboost"}
        self.assertIn(report["selected_model"], algorithms)
        for model in report["models"]:
            self.assertEqual(model["train_rows"], 240)
            self.assertEqual(model["test_rows"], 60)
        self.assertIn("Wrote", output.getvalue())

        console = StringIO()
        call_command("evaluate_models", str(source), stdout=console)
        self.assertEqual(json.loads(console.getvalue())["clean_rows"], 300)

    def test_seed_demo_is_repeatable_and_trains_models(self):
        source = self.write_csv()
        output = StringIO()
        arguments = {
            "dataset": str(source),
            "admin_password": "Local!Admin2026",
            "user_password": "Local!User2026",
            "stdout": output,
        }
        call_command("seed_demo", train=True, **arguments)
        call_command("seed_demo", **arguments)
        self.assertEqual(User.objects.filter(username="admin").count(), 1)
        self.assertEqual(User.objects.filter(username="demo@example.com").count(), 1)
        self.assertEqual(DatasetUpload.objects.count(), 1)
        self.assertEqual(ModelEvaluation.objects.count(), 3)
        self.assertEqual(ModelEvaluation.objects.filter(is_active=True).count(), 1)
        profile = UserProfile.objects.get(user__username="demo@example.com")
        self.assertEqual(profile.status, UserProfile.Status.APPROVED)
        self.assertIsNotNone(authenticate(username="admin", password="Local!Admin2026"))
        self.assertIsNotNone(authenticate(username="demo@example.com", password="Local!User2026"))
        self.assertIn("Trained 3 models", output.getvalue())

    def test_seed_demo_generates_uncommitted_random_passwords(self):
        output = StringIO()
        call_command("seed_demo", dataset=str(self.write_csv()), stdout=output)
        lines = output.getvalue().splitlines()
        admin_line = next(line for line in lines if line.startswith("Staff sign-in:"))
        user_line = next(line for line in lines if line.startswith("User sign-in:"))
        admin_password = admin_line.rsplit(" / ", 1)[1]
        user_password = user_line.rsplit(" / ", 1)[1]
        self.assertGreaterEqual(len(admin_password), 12)
        self.assertGreaterEqual(len(user_password), 12)
        self.assertNotEqual(admin_password, user_password)
        self.assertIsNotNone(authenticate(username="admin", password=admin_password))
        self.assertIsNotNone(authenticate(username="demo@example.com", password=user_password))

    def test_commands_reject_missing_dataset(self):
        missing = str(self.temp_root / "missing.csv")
        for command in ("seed_demo", "evaluate_models"):
            with (
                self.subTest(command=command),
                self.assertRaisesRegex(CommandError, "Dataset not found"),
            ):
                if command == "seed_demo":
                    call_command(command, dataset=missing)
                else:
                    call_command(command, missing)
