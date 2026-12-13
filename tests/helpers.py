import tempfile
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from userapp.models import UserProfile

User = get_user_model()


def sample_frame(rows=300):
    rng = np.random.default_rng(7)
    fraud_count = rows * 3 // 10
    target = np.array([1] * fraud_count + [0] * (rows - fraud_count))
    rng.shuffle(target)
    genuine_types = np.array(["PAYMENT", "CASH_IN", "DEBIT", "CASH_OUT"])
    fraud_types = np.array(["TRANSFER", "CASH_OUT"])
    types = np.array([rng.choice(fraud_types if label else genuine_types) for label in target])
    old_origin = rng.uniform(1_000, 50_000, rows).round(2)
    amount = (old_origin * rng.uniform(0.1, 0.9, rows)).round(2)
    new_origin = (old_origin - amount).round(2)
    old_destination = rng.uniform(100, 20_000, rows).round(2)
    new_destination = (old_destination + amount).round(2)
    fraud = target == 1
    amount[fraud] = old_origin[fraud]
    new_origin[fraud] = 0.0
    old_destination[fraud] = 0.0
    new_destination[fraud] = 0.0
    return pd.DataFrame(
        {
            "type": types,
            "amount": amount,
            "oldbalanceOrg": old_origin,
            "newbalanceOrig": new_origin,
            "oldbalanceDest": old_destination,
            "newbalanceDest": new_destination,
            "isFraud": target,
        }
    )


HIGH_RISK_TRANSACTION = {
    "transaction_type": "TRANSFER",
    "amount": "10000.00",
    "old_balance_origin": "10000.00",
    "new_balance_origin": "0.00",
    "old_balance_destination": "0.00",
    "new_balance_destination": "0.00",
}


class ProjectTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_directory = tempfile.TemporaryDirectory()
        cls.temp_root = Path(cls.temp_directory.name)
        cls.settings_override = override_settings(
            MEDIA_ROOT=cls.temp_root / "media",
            PRIVATE_DATA_ROOT=cls.temp_root / "storage",
            MODEL_ARTIFACT_ROOT=cls.temp_root / "artifacts",
        )
        cls.settings_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.settings_override.disable()
        cls.temp_directory.cleanup()

    def create_user(self, email="user@example.com", status=UserProfile.Status.APPROVED):
        user = User.objects.create_user(
            username=email,
            email=email,
            first_name="Test User",
            password="Banking!Pass2026",
        )
        UserProfile.objects.create(
            user=user,
            full_name="Test User",
            phone="+91 9876543210",
            address="Hyderabad",
            status=status,
        )
        return user

    def create_staff(self, username="staff"):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="Staff!Pass2026",
            is_staff=True,
            is_superuser=True,
        )

    def write_csv(self, frame=None):
        destination = self.temp_root / "csv" / f"{uuid.uuid4().hex}.csv"
        destination.parent.mkdir(parents=True, exist_ok=True)
        (sample_frame() if frame is None else frame).to_csv(destination, index=False)
        return destination
