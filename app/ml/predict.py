import json
import os

import joblib
import numpy as np
import pandas as pd

MODEL_DIR = os.path.dirname(__file__)

model = joblib.load(os.path.join(MODEL_DIR, "disease_model.pkl"))
label_encoder = joblib.load(os.path.join(MODEL_DIR, "label_encoder.pkl"))

with open(os.path.join(MODEL_DIR, "symptoms.json"), "r", encoding="utf-8") as f:
    symptoms = json.load(f)

# O(1) lookups instead of list.index() per selected symptom
SYMPTOM_INDEX = {name: i for i, name in enumerate(symptoms)}

# The model was fitted on a DataFrame; predicting with the same column
# names avoids sklearn's "X does not have valid feature names" warning.
_FEATURE_NAMES = list(getattr(model, "feature_names_in_", symptoms))


# Clean up typos / stray whitespace in the training labels for display.
DISPLAY_NAMES = {
    "Peptic ulcer diseae": "Peptic ulcer disease",
    "(vertigo) Paroymsal  Positional Vertigo": "Paroxysmal Positional Vertigo",
    "Osteoarthristis": "Osteoarthritis",
    "Dimorphic hemmorhoids(piles)": "Hemorrhoids (Piles)",
    "hepatitis A": "Hepatitis A",
}


def display_name(label):
    label = str(label)
    return DISPLAY_NAMES.get(label, label).strip()


def predict_disease(selected_symptoms):
    """Return (disease, confidence %) for a list of symptom keys."""

    input_data = np.zeros((1, len(_FEATURE_NAMES)))

    for symptom in selected_symptoms:
        index = SYMPTOM_INDEX.get(symptom)
        if index is not None:
            input_data[0, index] = 1

    frame = pd.DataFrame(input_data, columns=_FEATURE_NAMES)

    # One predict_proba call gives both the class and its confidence
    probabilities = model.predict_proba(frame)[0]
    best = int(np.argmax(probabilities))

    disease = label_encoder.inverse_transform([model.classes_[best]])[0]
    confidence = round(float(probabilities[best]) * 100, 2)

    return display_name(disease), confidence
