import ast
import os
from functools import lru_cache

import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def _read(name):
    return pd.read_csv(os.path.join(DATA_DIR, name))


# The source CSVs spell some diseases differently ("Diabetes " vs
# "Diabetes", "diseae" vs "disease", double spaces). Normalise every
# key so all datasets line up with the model's labels.
_ALIASES = {
    "peptic ulcer diseae": "peptic ulcer disease",
    "paroxysmal positional vertigo": "(vertigo) paroymsal positional vertigo",
    "osteoarthritis": "osteoarthristis",
    "hemorrhoids (piles)": "dimorphic hemmorhoids(piles)",
}


def _key(name):
    k = " ".join(str(name).lower().split())
    return _ALIASES.get(k, k)


def _first_rows(df, key):
    """Index a dataframe by normalised disease name -> first row (dict)."""
    out = {}
    for row in df.to_dict("records"):
        out.setdefault(_key(row[key]), row)
    return out


def _parse_list(value):
    if not isinstance(value, str):
        return []
    try:
        parsed = ast.literal_eval(value)
        return list(parsed) if isinstance(parsed, (list, tuple)) else [str(parsed)]
    except (ValueError, SyntaxError):
        return [value]


# Load once at import and pre-index — every lookup is then a dict hit
# instead of a full DataFrame scan per request.
_descriptions = _first_rows(_read("description.csv"), "Disease")
_medications = _first_rows(_read("medications.csv"), "Disease")
_diets = _first_rows(_read("diets.csv"), "Disease")
_precautions = _first_rows(_read("precautions_df.csv"), "Disease")

_workouts = {}
for _row in _read("workout_df.csv").to_dict("records"):
    _workouts.setdefault(_key(_row["disease"]), []).append(_row["workout"])


DOCTOR_MAP = {
    "Allergy": "Allergist",
    "Fungal infection": "Dermatologist",
    "Acne": "Dermatologist",
    "Psoriasis": "Dermatologist",
    "Impetigo": "Dermatologist",
    "GERD": "Gastroenterologist",
    "Peptic ulcer diseae": "Gastroenterologist",
    "Gastroenteritis": "Gastroenterologist",
    "Chronic cholestasis": "Hepatologist",
    "Jaundice": "Hepatologist",
    "hepatitis A": "Hepatologist",
    "Hepatitis B": "Hepatologist",
    "Hepatitis C": "Hepatologist",
    "Hepatitis D": "Hepatologist",
    "Hepatitis E": "Hepatologist",
    "Alcoholic hepatitis": "Hepatologist",
    "Diabetes ": "Endocrinologist",
    "Diabetes": "Endocrinologist",
    "Hypothyroidism": "Endocrinologist",
    "Hyperthyroidism": "Endocrinologist",
    "Hypoglycemia": "Endocrinologist",
    "Hypertension ": "Cardiologist",
    "Hypertension": "Cardiologist",
    "Heart attack": "Cardiologist",
    "Varicose veins": "Vascular Surgeon",
    "Migraine": "Neurologist",
    "Paralysis (brain hemorrhage)": "Neurologist",
    "(vertigo) Paroymsal  Positional Vertigo": "ENT Specialist",
    "Cervical spondylosis": "Orthopedic",
    "Osteoarthristis": "Orthopedic",
    "Arthritis": "Rheumatologist",
    "Bronchial Asthma": "Pulmonologist",
    "Pneumonia": "Pulmonologist",
    "Tuberculosis": "Pulmonologist",
    "AIDS": "Infectious Disease Specialist",
    "Malaria": "Infectious Disease Specialist",
    "Dengue": "Infectious Disease Specialist",
    "Typhoid": "Infectious Disease Specialist",
    "Chicken pox": "Infectious Disease Specialist",
    "Urinary tract infection": "Urologist",
    "Dimorphic hemmorhoids(piles)": "Proctologist",
    "Drug Reaction": "General Physician",
    "Common Cold": "General Physician",
}


DOCTOR_MAP = {_key(k): v for k, v in DOCTOR_MAP.items()}


@lru_cache(maxsize=128)
def _build(disease):

    disease = _key(disease)

    desc = _descriptions.get(disease)
    meds = _medications.get(disease)
    diet = _diets.get(disease)
    prec = _precautions.get(disease)

    precautions = []
    if prec:
        precautions = [
            prec.get(f"Precaution_{i}")
            for i in range(1, 5)
            if pd.notna(prec.get(f"Precaution_{i}"))
        ]

    return {
        "description": desc["Description"] if desc else "No description available.",
        "medicines": _parse_list(meds["Medication"]) if meds else [],
        "diet": _parse_list(diet["Diet"]) if diet else [],
        "precautions": precautions,
        "workout": list(_workouts.get(disease, [])),
        "doctor": DOCTOR_MAP.get(disease, "General Physician"),
    }


def get_recommendation(disease):
    """Return a fresh copy so callers can't mutate the cached result."""
    data = _build(disease or "")
    return {k: (list(v) if isinstance(v, list) else v) for k, v in data.items()}
