TARGET_COLUMN = "isFraud"
CATEGORICAL_COLUMN = "type"
TRANSACTION_TYPES = ("CASH_OUT", "PAYMENT", "CASH_IN", "TRANSFER", "DEBIT")
RAW_NUMERIC_FEATURES = (
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
)
ENGINEERED_NUMERIC_FEATURES = (
    "origin_balance_error",
    "destination_balance_error",
    "amount_to_origin_ratio",
    "origin_emptied",
    "origin_zero_before",
    "destination_zero_after",
)
NUMERIC_FEATURES = RAW_NUMERIC_FEATURES + ENGINEERED_NUMERIC_FEATURES
INPUT_COLUMNS = (CATEGORICAL_COLUMN, *RAW_NUMERIC_FEATURES)
FEATURE_COLUMNS = (CATEGORICAL_COLUMN, *NUMERIC_FEATURES)
REQUIRED_COLUMNS = (*INPUT_COLUMNS, TARGET_COLUMN)
RANDOM_STATE = 42

LOGISTIC_REGRESSION = "logistic_regression"
MULTINOMIAL_NB = "multinomial_nb"
ADABOOST = "adaboost"
ALGORITHM_LABELS = {
    LOGISTIC_REGRESSION: "Logistic Regression",
    MULTINOMIAL_NB: "Multinomial Naive Bayes",
    ADABOOST: "AdaBoost Classifier",
}
