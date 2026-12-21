"""Symptom suggestions, top-N conditions and urgency checks.

Built on the trained model plus two small lookup files produced by
build_meta.py — no extra runtime dependencies.
"""

import json
import os

import numpy as np

from app.ml.predict import (
    SYMPTOM_INDEX,
    _FEATURE_NAMES,
    display_name,
    label_encoder,
    model,
    symptoms,
)

ML_DIR = os.path.dirname(__file__)

with open(os.path.join(ML_DIR, "symptom_profiles.json"), encoding="utf-8") as f:
    _raw_profiles = json.load(f)

with open(os.path.join(ML_DIR, "symptom_severity.json"), encoding="utf-8") as f:
    SEVERITY = json.load(f)

# Duplicate training column — keep it for the model, hide it from people
HIDDEN = {s for s in symptoms if s.endswith(".1")}
VISIBLE = [s for s in symptoms if s not in HIDDEN]


def label(symptom):
    """'foul_smell_of urine' -> 'Foul smell of urine'."""
    return " ".join(symptom.replace("_", " ").split()).capitalize()


# model class order -> disease label
_CLASS_LABELS = list(label_encoder.inverse_transform(model.classes_))
_PROFILES = [_raw_profiles.get(lbl, {}) for lbl in _CLASS_LABELS]

# How often each symptom appears overall: used for starter suggestions
_POPULARITY = {}
for profile in _PROFILES:
    for s, share in profile.items():
        _POPULARITY[s] = _POPULARITY.get(s, 0) + share
STARTERS = [
    s for s, _ in sorted(_POPULARITY.items(), key=lambda kv: -kv[1])
    if s not in HIDDEN
][:8]

# Symptoms that should always prompt urgent care
RED_FLAGS = {
    "chest_pain", "coma", "slurred_speech", "weakness_of_one_body_side",
    "altered_sensorium", "stomach_bleeding", "blood_in_sputum",
    "acute_liver_failure", "bloody_stool",
}
EMERGENCY_DISEASES = {"Heart attack", "Paralysis (brain hemorrhage)"}

MIN_SYMPTOMS = 3
MIN_CONFIDENCE = 50.0


def _probabilities(selected):
    import pandas as pd

    row = np.zeros((1, len(_FEATURE_NAMES)))
    for s in selected:
        i = SYMPTOM_INDEX.get(s)
        if i is not None:
            row[0, i] = 1
    return model.predict_proba(pd.DataFrame(row, columns=_FEATURE_NAMES))[0]


def top_conditions(selected, k=3, probs=None):
    probs = _probabilities(selected) if probs is None else probs
    order = np.argsort(probs)[::-1][:k]
    return [
        {"disease": display_name(_CLASS_LABELS[i]), "confidence": round(float(probs[i]) * 100, 1)}
        for i in order
        if probs[i] > 0
    ]


def suggest(selected, k=8):
    """Symptoms people with the same likely conditions usually also have."""
    chosen = set(selected)
    if not chosen:
        return [{"value": s, "label": label(s)} for s in STARTERS]

    probs = _probabilities(selected)
    scores = {}
    for weight, profile in zip(probs, _PROFILES):
        # every disease that shares a picked symptom stays in play a little
        overlap = any(s in profile for s in chosen)
        w = weight + (0.02 if overlap else 0)
        if w <= 0:
            continue
        for s, share in profile.items():
            if s not in chosen and s not in HIDDEN:
                scores[s] = scores.get(s, 0) + w * share

    ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:k]
    return [{"value": s, "label": label(s)} for s, score in ranked if score > 0.01]


def urgency(selected, disease=None):
    """Return None, or {'level': 'emergency'|'soon', 'message': ...}."""
    flags = [s for s in selected if s in RED_FLAGS]
    if flags or (disease and disease in EMERGENCY_DISEASES):
        names = ", ".join(label(s).lower() for s in flags) or disease.lower()
        return {
            "level": "emergency",
            "message": f"Seek medical care immediately — {names} can be a sign of a serious condition.",
        }

    weights = [SEVERITY.get(s, 0) for s in selected]
    if weights and (max(weights) >= 7 or sum(weights) >= 24):
        return {
            "level": "soon",
            "message": "Some of these symptoms are severe. Please see a doctor within a day or two.",
        }
    return None
