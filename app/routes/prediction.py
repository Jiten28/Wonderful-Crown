from flask import Blueprint, flash, render_template, request
from flask_login import current_user, login_required

from app import db
from app.ml.predict import predict_disease, symptoms as all_symptoms
from app.ml.recommend import get_recommendation
from app.models.prediction_history import PredictionHistory

prediction_bp = Blueprint("prediction", __name__)

# Pre-computed (value, label) pairs so the template doesn't re-format
# ~130 option labels on every request.
SYMPTOM_OPTIONS = [
    (s, s.replace("_", " ").strip().capitalize()) for s in all_symptoms
]
_VALID_SYMPTOMS = set(all_symptoms)


@prediction_bp.route("/prediction", methods=["GET", "POST"])
@login_required
def prediction():

    result = None
    selected = []

    if request.method == "POST":

        # Ignore anything that isn't a known symptom, keep order, drop dupes
        selected = list(dict.fromkeys(
            s for s in request.form.getlist("symptoms") if s in _VALID_SYMPTOMS
        ))

        if not selected:
            flash("Please select at least one symptom before predicting.", "warning")
        else:
            disease, confidence = predict_disease(selected)

            db.session.add(PredictionHistory(
                user_id=current_user.id,
                disease=disease,
                confidence=confidence,
                symptoms=", ".join(selected),
            ))
            db.session.commit()

            result = {
                "disease": disease,
                "confidence": confidence,
                "recommendation": get_recommendation(disease),
            }

    return render_template(
        "dashboard/prediction.html",
        result=result,
        symptoms=SYMPTOM_OPTIONS,
        selected=set(selected),
    )
