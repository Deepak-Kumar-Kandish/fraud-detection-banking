from dataclasses import dataclass

import numpy as np
import pandas as pd
from pandas.errors import EmptyDataError, ParserError

from .constants import RAW_NUMERIC_FEATURES, REQUIRED_COLUMNS, TARGET_COLUMN, TRANSACTION_TYPES


class DatasetValidationError(ValueError):
    pass


@dataclass(frozen=True)
class DatasetSummary:
    row_count: int
    fraud_count: int
    genuine_count: int
    duplicate_count: int

    @property
    def fraud_rate(self):
        return self.fraud_count / self.row_count if self.row_count else 0.0


def load_dataset(source, min_rows=40, min_class_rows=5):
    try:
        frame = pd.read_csv(source)
    except (EmptyDataError, ParserError, UnicodeDecodeError) as exc:
        raise DatasetValidationError("The uploaded file is not a readable CSV dataset.") from exc

    frame.columns = [str(column).strip() for column in frame.columns]
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise DatasetValidationError(f"Missing required columns: {', '.join(missing)}.")

    frame = frame.loc[:, list(REQUIRED_COLUMNS)].copy()
    types = frame["type"].astype("string").str.strip().str.upper()
    types = types.mask(types.eq(""), pd.NA)
    unknown = sorted(set(types.dropna().unique()) - set(TRANSACTION_TYPES))
    if unknown:
        allowed = ", ".join(TRANSACTION_TYPES)
        raise DatasetValidationError(
            f"Unknown transaction type '{unknown[0]}'. Allowed: {allowed}."
        )
    frame["type"] = types.astype(object).where(types.notna(), np.nan)

    for column in RAW_NUMERIC_FEATURES:
        raw = frame[column]
        numeric = pd.to_numeric(raw, errors="coerce")
        nonempty = raw.notna() & raw.astype("string").str.strip().ne("")
        if (nonempty & numeric.isna()).any():
            raise DatasetValidationError(f"Column '{column}' contains non-numeric values.")
        values = numeric.to_numpy(dtype=float, na_value=np.nan)
        if np.isinf(values).any():
            raise DatasetValidationError(f"Column '{column}' contains infinite values.")
        if (numeric.dropna() < 0).any():
            raise DatasetValidationError(f"Column '{column}' cannot contain negative values.")
        frame[column] = numeric.astype(float)

    raw_target = frame[TARGET_COLUMN]
    if raw_target.isna().any() or raw_target.astype("string").str.strip().eq("").any():
        raise DatasetValidationError("The 'isFraud' target cannot contain missing values.")
    target = pd.to_numeric(raw_target, errors="coerce")
    if target.isna().any() or not target.isin([0, 1]).all():
        raise DatasetValidationError("The 'isFraud' target must contain only 0 and 1.")
    frame[TARGET_COLUMN] = target.astype("int8")

    duplicate_count = int(frame.duplicated().sum())
    frame = frame.drop_duplicates().reset_index(drop=True)
    if len(frame) < min_rows:
        raise DatasetValidationError(f"At least {min_rows} unique transactions are required.")

    fraud_count = int(frame[TARGET_COLUMN].sum())
    genuine_count = len(frame) - fraud_count
    if min(fraud_count, genuine_count) < min_class_rows:
        raise DatasetValidationError(
            f"Each class needs at least {min_class_rows} transactions after deduplication."
        )

    summary = DatasetSummary(len(frame), fraud_count, genuine_count, duplicate_count)
    return frame, summary
