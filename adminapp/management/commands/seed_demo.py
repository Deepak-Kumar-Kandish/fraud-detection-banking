import secrets
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from adminapp.models import DatasetUpload
from adminapp.services import import_dataset_file, train_dataset
from userapp.models import UserProfile

User = get_user_model()


class Command(BaseCommand):
    help = "Create local demo accounts, import the bundled dataset, and optionally train models."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dataset", default=str(settings.BASE_DIR / "data/sample_transactions.csv")
        )
        parser.add_argument("--train", action="store_true")
        parser.add_argument("--admin-password")
        parser.add_argument("--user-password")

    @transaction.atomic
    def handle(self, *args, **options):
        source = Path(options["dataset"])
        if not source.is_file():
            raise CommandError(f"Dataset not found: {source}")

        admin_password = options["admin_password"]
        admin, admin_created = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@example.com", "is_staff": True, "is_superuser": True},
        )
        if admin_created or admin_password:
            admin_password = admin_password or secrets.token_urlsafe(10)
            admin.is_staff = True
            admin.is_superuser = True
            admin.set_password(admin_password)
            admin.save()

        user_password = options["user_password"]
        email = "demo@example.com"
        user, user_created = User.objects.get_or_create(
            username=email,
            defaults={"email": email, "first_name": "Demo User"},
        )
        if user_created or user_password:
            user_password = user_password or secrets.token_urlsafe(10)
            user.set_password(user_password)
            user.save()
        UserProfile.objects.update_or_create(
            user=user,
            defaults={
                "full_name": "Demo User",
                "phone": "+91 9876543210",
                "address": "Hyderabad (demo account)",
                "status": UserProfile.Status.APPROVED,
            },
        )

        dataset = DatasetUpload.objects.filter(original_name=source.name).first()
        if dataset is None:
            dataset = import_dataset_file(source, admin)
        if options["train"]:
            evaluations = train_dataset(dataset, user=admin)
            self.stdout.write(self.style.SUCCESS(f"Trained {len(evaluations)} models."))

        self.stdout.write(self.style.SUCCESS(f"Demo dataset ready: {dataset.original_name}"))
        if admin_password:
            self.stdout.write(f"Staff sign-in: admin / {admin_password}")
        if user_password:
            self.stdout.write(f"User sign-in: {email} / {user_password}")
