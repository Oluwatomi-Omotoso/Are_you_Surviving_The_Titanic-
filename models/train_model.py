"""
Train the survival model used by app.py.

    python models/train_model.py

Writes two files next to this script:
  - titanic_survival_model.pkl : full scikit-learn pipeline (preprocessing + model)
  - model_card.json            : cross-validated scores, feature importance and
                                 fare ranges the app uses for its sliders

The pipeline takes the passenger exactly as the app collects it, so there is no
hand-encoding step to get out of sync:

    Pclass (1/2/3), Sex ("male"/"female"), Age, SibSp, Parch, Fare, Embarked ("S"/"C"/"Q")
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.model_selection import RepeatedStratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "Res" / "train.csv"

FEATURES = ["Pclass", "Sex", "Age", "SibSp", "Parch", "Fare", "Embarked"]
NUMERIC = ["Pclass", "Age", "SibSp", "Parch", "Fare"]
CATEGORICAL = ["Sex", "Embarked"]


def build_pipeline() -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), NUMERIC),
            (
                "cat",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]
                ),
                CATEGORICAL,
            ),
        ]
    )
    model = GradientBoostingClassifier(
        n_estimators=200,
        max_depth=3,
        min_samples_leaf=20,  # every split needs 20+ passengers: smoother odds, same accuracy
        learning_rate=0.05,
        subsample=0.8,
        random_state=42,
    )
    return Pipeline(steps=[("preprocessor", preprocessor), ("classifier", model)])


def main() -> None:
    df = pd.read_csv(DATA)
    X, y = df[FEATURES], df["Survived"]

    # 5-fold CV, repeated 3 times, so the scores in the app are honest out-of-sample numbers.
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=0)
    scores = cross_validate(
        build_pipeline(), X, y, cv=cv, scoring=["accuracy", "precision", "recall", "f1", "roc_auc"]
    )
    cv_summary = {k.replace("test_", ""): round(float(v.mean()), 4) for k, v in scores.items() if k.startswith("test_")}
    print("Cross-validated scores:", cv_summary)

    pipeline = build_pipeline().fit(X, y)

    # Which inputs move the prediction most? (drop in accuracy when a column is shuffled)
    imp = permutation_importance(pipeline, X, y, n_repeats=20, random_state=0, scoring="accuracy")
    importance = {f: round(float(m), 4) for f, m in zip(FEATURES, imp.importances_mean)}
    print("Permutation importance:", importance)

    fare_ranges = {}
    for pclass, fares in df.groupby("Pclass")["Fare"]:
        fares = fares[fares > 0]  # a handful of crew/guest tickets were recorded as £0
        fare_ranges[str(pclass)] = {
            "low": round(float(np.percentile(fares, 5)), 2),
            "median": round(float(fares.median()), 2),
            "high": round(float(np.percentile(fares, 95)), 2),
            "max": round(float(fares.max()), 2),
        }

    joblib.dump(pipeline, HERE / "titanic_survival_model.pkl")
    card = {
        "model": "GradientBoostingClassifier (200 trees, depth 3, min 20 passengers per leaf)",
        "features": FEATURES,
        "trained_on_rows": int(len(df)),
        "base_survival_rate": round(float(y.mean()), 4),
        "cv": cv_summary,
        "cv_scheme": "5-fold stratified, repeated 3x",
        "permutation_importance": importance,
        "fare_ranges": fare_ranges,
        "sklearn_version": sklearn.__version__,
    }
    (HERE / "model_card.json").write_text(json.dumps(card, indent=2))
    print("Saved model and model_card.json")


if __name__ == "__main__":
    main()
