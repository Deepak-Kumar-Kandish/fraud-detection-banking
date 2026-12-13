import hashlib
import json
from pathlib import Path

import sklearn
from django.core.management.base import BaseCommand, CommandError

from adminapp.ml.training import select_best_result, train_models
from adminapp.ml.validation import DatasetValidationError, load_dataset


class Command(BaseCommand):
    help = "Evaluate all classifiers on a transaction CSV and optionally write a JSON report."

    def add_arguments(self, parser):
        parser.add_argument("dataset")
        parser.add_argument("--output")

    def handle(self, *args, **options):
        source = Path(options["dataset"])
        if not source.is_file():
            raise CommandError(f"Dataset not found: {source}")
        try:
            frame, summary = load_dataset(source)
        except DatasetValidationError as exc:
            raise CommandError(str(exc)) from exc
        results = train_models(frame)
        best = select_best_result(results)
        report = {
            "dataset": source.name,
            "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "source_rows": len(frame) + summary.duplicate_count,
            "clean_rows": summary.row_count,
            "fraud_rows": summary.fraud_count,
            "genuine_rows": summary.genuine_count,
            "duplicates_removed": summary.duplicate_count,
            "transaction_types": {
                str(key): int(value)
                for key, value in frame["type"].value_counts().sort_index().items()
            },
            "random_state": 42,
            "test_size": 0.2,
            "threshold": 0.5,
            "scikit_learn_version": sklearn.__version__,
            "selected_model": best.algorithm,
            "models": [
                {
                    "algorithm": result.algorithm,
                    "label": result.label,
                    "train_rows": result.train_rows,
                    "test_rows": result.test_rows,
                    "metrics": result.metrics,
                    "confusion_matrix": result.confusion,
                }
                for result in results
            ],
        }
        rendered = json.dumps(report, indent=2)
        if options["output"]:
            output = Path(options["output"])
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(f"{rendered}\n", encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"Wrote {output}"))
        else:
            self.stdout.write(rendered)
