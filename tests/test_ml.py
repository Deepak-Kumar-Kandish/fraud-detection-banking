import pandas as pd

from adminapp.ml.constants import ALGORITHM_LABELS, REQUIRED_COLUMNS
from adminapp.ml.features import TransactionFeatureEngineer
from adminapp.ml.training import (
    build_pipeline,
    load_artifact,
    predict_transaction,
    save_artifact,
    select_best_result,
    train_models,
)
from adminapp.ml.validation import DatasetValidationError, load_dataset

from .helpers import ProjectTestCase, sample_frame


class DatasetValidationTests(ProjectTestCase):
    def test_deduplicates_and_ignores_extra_columns(self):
        frame = sample_frame()
        frame["customer_age"] = 25
        duplicated = pd.concat([frame, frame.iloc[:2]], ignore_index=True)
        cleaned, summary = load_dataset(self.write_csv(duplicated))
        self.assertEqual(summary.row_count, 300)
        self.assertEqual(summary.duplicate_count, 2)
        self.assertEqual(summary.fraud_count, 90)
        self.assertEqual(tuple(cleaned.columns), REQUIRED_COLUMNS)
        self.assertNotIn("customer_age", cleaned.columns)

    def test_rejects_invalid_schema_and_values(self):
        cases = []
        missing = sample_frame().drop(columns=["isFraud"])
        cases.append((missing, "Missing required columns"))
        negative = sample_frame()
        negative.loc[0, "amount"] = -1
        cases.append((negative, "cannot contain negative"))
        bad_target = sample_frame()
        bad_target.loc[0, "isFraud"] = 2
        cases.append((bad_target, "only 0 and 1"))
        bad_type = sample_frame()
        bad_type.loc[0, "type"] = "CRYPTO"
        cases.append((bad_type, "Unknown transaction type"))
        non_numeric = sample_frame()
        non_numeric["amount"] = non_numeric["amount"].astype(str)
        non_numeric.loc[0, "amount"] = "not-a-number"
        cases.append((non_numeric, "non-numeric"))
        for frame, message in cases:
            with (
                self.subTest(message=message),
                self.assertRaisesRegex(DatasetValidationError, message),
            ):
                load_dataset(self.write_csv(frame))


class MachineLearningTests(ProjectTestCase):
    def test_feature_engineering(self):
        row = sample_frame().iloc[[0]].drop(columns=["isFraud"]).copy()
        row.iloc[0] = ["TRANSFER", 1000.0, 1000.0, 0.0, 0.0, 0.0]
        transformed = TransactionFeatureEngineer().transform(row).iloc[0]
        self.assertEqual(transformed["origin_balance_error"], 0)
        self.assertEqual(transformed["destination_balance_error"], 1000)
        self.assertEqual(transformed["amount_to_origin_ratio"], 1000 / 1001)
        self.assertEqual(transformed["origin_emptied"], 1)

    def test_trains_all_models_and_loads_trusted_artifact(self):
        frame = sample_frame()
        results = train_models(frame)
        self.assertEqual({item.algorithm for item in results}, set(ALGORITHM_LABELS))
        for result in results:
            self.assertEqual(result.train_rows, 240)
            self.assertEqual(result.test_rows, 60)
            self.assertEqual(sum(result.confusion.values()), 60)
            for value in result.metrics.values():
                self.assertGreaterEqual(value, 0)
                self.assertLessEqual(value, 1)
        steps = list(build_pipeline("adaboost").named_steps)
        self.assertEqual(steps, ["features", "preprocess", "resample", "classifier"])

        best = select_best_result(results)
        name = save_artifact(best, self.temp_root / "artifacts")
        payload = load_artifact(self.temp_root / "artifacts", name)
        fraud = predict_transaction(
            payload,
            {
                "type": "TRANSFER",
                "amount": 10_000,
                "oldbalanceOrg": 10_000,
                "newbalanceOrig": 0,
                "oldbalanceDest": 0,
                "newbalanceDest": 0,
            },
        )
        genuine = predict_transaction(
            payload,
            {
                "type": "PAYMENT",
                "amount": 100,
                "oldbalanceOrg": 1_000,
                "newbalanceOrig": 900,
                "oldbalanceDest": 500,
                "newbalanceDest": 600,
            },
        )
        self.assertTrue(fraud.is_fraud)
        self.assertGreater(fraud.probability, 0.8)
        self.assertFalse(genuine.is_fraud)
        with self.assertRaises(ValueError):
            load_artifact(self.temp_root / "artifacts", f"../{name}")
