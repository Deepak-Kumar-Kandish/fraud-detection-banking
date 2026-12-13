# Data directory

`sample_transactions.csv` is generated synthetic data for local setup and demonstration only. It is not taken from customers or the reference dataset.

The larger `fraud_detection.csv` supplied with the original project is intentionally ignored by Git. Its exact provenance and redistribution terms were not verified. To evaluate or train on that file, place it at `data/fraud_detection.csv` locally or pass another path:

```bash
python manage.py evaluate_models /path/to/fraud_detection.csv --output docs/model_metrics.json
python manage.py seed_demo --dataset /path/to/fraud_detection.csv --train
```

Uploaded copies are stored outside public media under `PRIVATE_DATA_ROOT`. Do not commit real customer data, account identifiers, database dumps, sessions, or credentials.
