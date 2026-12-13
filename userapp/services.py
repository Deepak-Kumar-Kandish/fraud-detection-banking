from django.conf import settings

from adminapp.ml.training import load_artifact, predict_transaction
from adminapp.models import Prediction


def create_prediction(user, evaluation, cleaned_data):
    transaction = {
        "type": cleaned_data["transaction_type"],
        "amount": float(cleaned_data["amount"]),
        "oldbalanceOrg": float(cleaned_data["old_balance_origin"]),
        "newbalanceOrig": float(cleaned_data["new_balance_origin"]),
        "oldbalanceDest": float(cleaned_data["old_balance_destination"]),
        "newbalanceDest": float(cleaned_data["new_balance_destination"]),
    }
    payload = load_artifact(settings.MODEL_ARTIFACT_ROOT, evaluation.artifact_name)
    outcome = predict_transaction(payload, transaction)
    return Prediction.objects.create(
        user=user,
        evaluation=evaluation,
        transaction_type=cleaned_data["transaction_type"],
        amount=cleaned_data["amount"],
        old_balance_origin=cleaned_data["old_balance_origin"],
        new_balance_origin=cleaned_data["new_balance_origin"],
        old_balance_destination=cleaned_data["old_balance_destination"],
        new_balance_destination=cleaned_data["new_balance_destination"],
        is_fraud=outcome.is_fraud,
        fraud_probability=outcome.probability,
    )
