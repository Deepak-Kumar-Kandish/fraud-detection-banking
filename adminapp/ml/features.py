import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

from .constants import FEATURE_COLUMNS, RAW_NUMERIC_FEATURES


class TransactionFeatureEngineer(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        frame = X.copy()
        for column in RAW_NUMERIC_FEATURES:
            frame[column] = frame[column].astype(float)

        amount = frame["amount"]
        old_origin = frame["oldbalanceOrg"]
        new_origin = frame["newbalanceOrig"]
        old_destination = frame["oldbalanceDest"]
        new_destination = frame["newbalanceDest"]

        frame["origin_balance_error"] = (new_origin + amount - old_origin).abs()
        frame["destination_balance_error"] = (old_destination + amount - new_destination).abs()
        frame["amount_to_origin_ratio"] = amount / (old_origin + 1.0)
        frame["origin_emptied"] = ((old_origin > 0) & (new_origin == 0)).astype(float)
        frame["origin_zero_before"] = (old_origin == 0).astype(float)
        frame["destination_zero_after"] = (new_destination == 0).astype(float)
        frame = frame.replace([np.inf, -np.inf], np.nan)
        return frame.loc[:, list(FEATURE_COLUMNS)]

    def get_feature_names_out(self, input_features=None):
        return np.asarray(FEATURE_COLUMNS, dtype=object)
