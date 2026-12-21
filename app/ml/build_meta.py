"""Build the small lookup files the prediction page uses.

Run after (re)training:  python -m app.ml.build_meta

- symptom_profiles.json : disease -> {symptom: share of cases that have it}
- symptom_severity.json : symptom -> severity weight (1-7)
"""

import json
import os

import pandas as pd

ML_DIR = os.path.dirname(__file__)
BASE_DIR = os.path.dirname(os.path.dirname(ML_DIR))


def _norm(name):
    return "".join(str(name).split()).lower()


def build():
    train = pd.read_csv(os.path.join(BASE_DIR, "dataset", "disease", "Training.csv"))
    train = train.loc[:, ~train.columns.str.contains("^Unnamed")]

    with open(os.path.join(ML_DIR, "symptoms.json"), encoding="utf-8") as f:
        symptoms = json.load(f)

    profiles = {}
    for disease, rows in train.groupby("prognosis"):
        share = rows[[s for s in symptoms if s in rows.columns]].mean()
        profiles[str(disease)] = {
            s: round(float(v), 3) for s, v in share.items() if v > 0
        }

    severity_df = pd.read_csv(
        os.path.join(BASE_DIR, "dataset", "medicine", "Symptom-severity.csv")
    )
    by_norm = {_norm(s): s for s in symptoms}
    severity = {}
    for _, row in severity_df.iterrows():
        key = by_norm.get(_norm(row["Symptom"]))
        if key:
            severity[key] = int(row["weight"])

    with open(os.path.join(ML_DIR, "symptom_profiles.json"), "w", encoding="utf-8") as f:
        json.dump(profiles, f, separators=(",", ":"))
    with open(os.path.join(ML_DIR, "symptom_severity.json"), "w", encoding="utf-8") as f:
        json.dump(severity, f, separators=(",", ":"))

    print(f"Profiles: {len(profiles)} diseases, severity: {len(severity)} symptoms")


if __name__ == "__main__":
    build()
