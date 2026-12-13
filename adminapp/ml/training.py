import os
import tempfile
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from imblearn.over_sampling import RandomOverSampler
from imblearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import AdaBoostClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline as SklearnPipeline
from sklearn.preprocessing import (
    FunctionTransformer,
    MinMaxScaler,
    OneHotEncoder,
    RobustScaler,
)

from .constants import (
    ADABOOST,
    ALGORITHM_LABELS,
    CATEGORICAL_COLUMN,
    FEATURE_COLUMNS,
    INPUT_COLUMNS,
    LOGISTIC_REGRESSION,
    MULTINOMIAL_NB,
    NUMERIC_FEATURES,
    RANDOM_STATE,
    TARGET_COLUMN,
)
from .features import TransactionFeatureEngineer


@dataclass
class EvaluationResult:
    algorithm: str
    label: str
    pipeline: Pipeline
    metrics: dict[str, float]
    confusion: dict[str, int]
    train_rows: int
    test_rows: int


@dataclass(frozen=True)
class PredictionOutcome:
    is_fraud: bool
    probability: float


def build_pipeline(algorithm):
    numeric_steps = [("impute", SimpleImputer(strategy="median"))]
    if algorithm == LOGISTIC_REGRESSION:
        numeric_steps.extend(
            [
                ("log", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
                ("scale", RobustScaler()),
            ]
        )
        classifier = LogisticRegression(max_iter=1500, random_state=RANDOM_STATE)
    elif algorithm == MULTINOMIAL_NB:
        numeric_steps.extend(
            [
                ("log", FunctionTransformer(np.log1p, feature_names_out="one-to-one")),
                ("scale", MinMaxScaler()),
            ]
        )
        classifier = MultinomialNB()
    elif algorithm == ADABOOST:
        classifier = AdaBoostClassifier(
            n_estimators=120, learning_rate=0.5, random_state=RANDOM_STATE
        )
    else:
        raise ValueError(f"Unsupported algorithm: {algorithm}")

    preprocessor = ColumnTransformer(
        [
            ("numeric", SklearnPipeline(numeric_steps), list(NUMERIC_FEATURES)),
            (
                "categorical",
                SklearnPipeline(
                    [
                        ("impute", SimpleImputer(strategy="most_frequent")),
                        (
                            "encode",
                            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                        ),
                    ]
                ),
                [CATEGORICAL_COLUMN],
            ),
        ],
        sparse_threshold=0.0,
    )
    return Pipeline(
        [
            ("features", TransactionFeatureEngineer()),
            ("preprocess", preprocessor),
            ("resample", RandomOverSampler(random_state=RANDOM_STATE)),
            ("classifier", classifier),
        ]
    )


def train_models(frame, algorithms=None, threshold=0.5, test_size=0.2):
    algorithms = tuple(algorithms or ALGORITHM_LABELS)
    unknown = set(algorithms) - set(ALGORITHM_LABELS)
    if unknown:
        raise ValueError(f"Unsupported algorithms: {', '.join(sorted(unknown))}")

    X = frame.loc[:, list(INPUT_COLUMNS)]
    y = frame[TARGET_COLUMN].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    results = []
    for algorithm in algorithms:
        pipeline = build_pipeline(algorithm)
        pipeline.fit(X_train, y_train)
        classes = pipeline.named_steps["classifier"].classes_
        fraud_index = int(np.flatnonzero(classes == 1)[0])
        probabilities = pipeline.predict_proba(X_test)[:, fraud_index]
        predictions = (probabilities >= threshold).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_test, predictions, labels=[0, 1]).ravel()
        metrics = {
            "accuracy": float(accuracy_score(y_test, predictions)),
            "precision": float(precision_score(y_test, predictions, zero_division=0)),
            "recall": float(recall_score(y_test, predictions, zero_division=0)),
            "f1_score": float(f1_score(y_test, predictions, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_test, probabilities)),
            "pr_auc": float(average_precision_score(y_test, probabilities)),
        }
        results.append(
            EvaluationResult(
                algorithm=algorithm,
                label=ALGORITHM_LABELS[algorithm],
                pipeline=pipeline,
                metrics=metrics,
                confusion={"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
                train_rows=len(X_train),
                test_rows=len(X_test),
            )
        )
    return results


def select_best_result(results):
    if not results:
        raise ValueError("At least one evaluation result is required.")
    return max(
        results,
        key=lambda result: (
            result.metrics["f1_score"],
            result.metrics["pr_auc"],
            result.metrics["recall"],
        ),
    )


def save_artifact(result, artifact_root, threshold=0.5):
    root = Path(artifact_root)
    root.mkdir(parents=True, exist_ok=True)
    artifact_name = f"{result.algorithm}-{uuid.uuid4().hex}.joblib"
    destination = root / artifact_name
    payload = {
        "algorithm": result.algorithm,
        "label": result.label,
        "pipeline": result.pipeline,
        "threshold": float(threshold),
        "input_columns": INPUT_COLUMNS,
        "feature_columns": FEATURE_COLUMNS,
        "sklearn_version": sklearn.__version__,
        "created_at": datetime.now(UTC).isoformat(),
    }
    temporary_name = None
    try:
        with tempfile.NamedTemporaryFile(dir=root, prefix=".training-", delete=False) as handle:
            temporary_name = handle.name
        joblib.dump(payload, temporary_name, compress=3)
        os.chmod(temporary_name, 0o600)
        os.replace(temporary_name, destination)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)
    return artifact_name


@lru_cache(maxsize=8)
def _load_cached_artifact(path_string, modified_ns):
    del modified_ns
    with open(path_string, "rb") as handle:
        payload = joblib.load(handle)
    if not isinstance(payload, dict) or tuple(payload.get("input_columns", ())) != INPUT_COLUMNS:
        raise ValueError("The model artifact schema is incompatible with this application.")
    return payload


def load_artifact(artifact_root, artifact_name):
    root = Path(artifact_root).resolve()
    if Path(artifact_name).name != artifact_name:
        raise ValueError("Invalid model artifact name.")
    path = (root / artifact_name).resolve()
    if path.parent != root or path.suffix != ".joblib":
        raise ValueError("Invalid model artifact path.")
    return _load_cached_artifact(str(path), path.stat().st_mtime_ns)


def predict_transaction(payload, transaction):
    raw_features = {
        column: transaction[column]
        for column in (
            "type",
            "amount",
            "oldbalanceOrg",
            "newbalanceOrig",
            "oldbalanceDest",
            "newbalanceDest",
        )
    }
    frame = pd.DataFrame([raw_features], columns=list(INPUT_COLUMNS))
    pipeline = payload["pipeline"]
    classes = pipeline.named_steps["classifier"].classes_
    fraud_index = int(np.flatnonzero(classes == 1)[0])
    probability = float(pipeline.predict_proba(frame)[0, fraud_index])
    threshold = float(payload["threshold"])
    return PredictionOutcome(probability >= threshold, probability)
