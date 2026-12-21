from flask import Blueprint, flash, jsonify, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.ml import insights
from app.ml.predict import predict_disease
from app.ml.recommend import get_recommendation
from app.models.prediction_history import PredictionHistory

prediction_bp = Blueprint("prediction", __name__)

# (value, label) pairs, sorted A-Z for the picker and the browse panel
SYMPTOM_OPTIONS = sorted(
    ((s, insights.label(s)) for s in insights.VISIBLE), key=lambda o: o[1]
)
_VALID = set(insights.VISIBLE)


def _clean(values):
    """Known symptoms only, original order, no duplicates."""
    return list(dict.fromkeys(s for s in values if s in _VALID))


def _booking_target(specialist):
    from app.routes.home import SPECIALTIES

    bookable = {s["name"] for s in SPECIALTIES}
    target = specialist if specialist in bookable else "General Physician"
    return {
        "specialty": target,
        "exact": target == specialist,
        "url": url_for("home.doctor", specialty=target),
    }


@prediction_bp.route("/prediction", methods=["GET", "POST"])
@login_required
def prediction():

    result = None
    selected = []

    if request.method == "POST":
        selected = _clean(request.form.getlist("symptoms"))

        if not selected:
            flash("Please select at least one symptom before predicting.", "warning")
        else:
            disease, confidence = predict_disease(selected)
            conclusive = (
                len(selected) >= insights.MIN_SYMPTOMS
                and confidence >= insights.MIN_CONFIDENCE
            )

            result = {
                "disease": disease,
                "confidence": confidence,
                "conclusive": conclusive,
                "top": insights.top_conditions(selected),
                "urgency": insights.urgency(selected, disease if conclusive else None),
            }

            if conclusive:
                recommendation = get_recommendation(disease)
                result["recommendation"] = recommendation
                result["booking"] = _booking_target(recommendation["doctor"])

                db.session.add(PredictionHistory(
                    user_id=current_user.id,
                    disease=disease,
                    confidence=confidence,
                    symptoms=", ".join(selected),
                ))
                db.session.commit()

    return render_template(
        "dashboard/prediction.html",
        result=result,
        symptoms=SYMPTOM_OPTIONS,
        selected=selected,
        suggestions=insights.suggest(selected),
        min_symptoms=insights.MIN_SYMPTOMS,
    )


@prediction_bp.route("/api/symptoms/suggest")
@login_required
def suggest_symptoms():
    selected = _clean(request.args.getlist("s"))
    return jsonify(
        suggestions=insights.suggest(selected),
        urgency=insights.urgency(selected),
    )
