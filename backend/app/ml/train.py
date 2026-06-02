"""Train the crash severity / risk prediction pipeline.

CLI:
    python -m app.ml.train --data /data/raw/us_accidents.csv \
        --out /app/app/ml/artifacts/severity_model.joblib \
        --schema /app/app/ml/artifacts/feature_schema.json \
        --algo hgb               # hgb | xgb | rf
        --rows 200000            # cap for fast iteration

If `--data` is missing or the file does not exist, falls back to the synthetic
event generator so the pipeline can train end-to-end without the Kaggle dump.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .features import (
    BOOLEAN_COLUMNS,
    CATEGORICAL_COLUMNS,
    CYCLICAL_TIME_COLUMNS,
    FEATURE_COLUMNS,
    NUMERIC_COLUMNS,
    build_feature_frame,
    severity_targets,
)


def _load_dataset(path: str | None, rows: int | None) -> pd.DataFrame:
    if path and Path(path).exists():
        print(f"[train] Loading dataset from {path}")
        df = pd.read_csv(path, low_memory=False)
        df = _normalize_kaggle(df)
    else:
        print("[train] Dataset not found; generating synthetic events")
        from app.etl.synthetic import generate_events

        df = pd.DataFrame(generate_events(80_000))
    if rows and len(df) > rows:
        df = df.sample(rows, random_state=42).reset_index(drop=True)
    return df


def _normalize_kaggle(df: pd.DataFrame) -> pd.DataFrame:
    """Map Kaggle US Accidents columns to our internal schema."""
    rename = {
        "Severity": "severity",
        "Start_Time": "start_time",
        "End_Time": "end_time",
        "Start_Lat": "lat",
        "Start_Lng": "lon",
        "Street": "street",
        "City": "city",
        "State": "state",
        "Timezone": "timezone",
        "Temperature(F)": "temperature_f",
        "Humidity(%)": "humidity_pct",
        "Visibility(mi)": "visibility_mi",
        "Wind_Speed(mph)": "wind_speed_mph",
        "Precipitation(in)": "precipitation_in",
        "Pressure(in)": "pressure_in",
        "Weather_Condition": "weather_condition",
        "Traffic_Signal": "traffic_signal",
        "Junction": "junction",
        "Crossing": "crossing",
        "Stop": "stop",
        "Roundabout": "roundabout",
        "Railway": "railway",
        "Sunrise_Sunset": "sunrise_sunset",
        "ID": "source_id",
    }
    df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
    return df


def _pipeline(algo: str) -> Pipeline:
    numeric_features = NUMERIC_COLUMNS + BOOLEAN_COLUMNS + CYCLICAL_TIME_COLUMNS
    pre = ColumnTransformer(
        [
            (
                "num",
                Pipeline(
                    [
                        ("imp", SimpleImputer(strategy="median")),
                        ("sc", StandardScaler()),
                    ]
                ),
                numeric_features,
            ),
            (
                "cat",
                Pipeline(
                    [
                        ("imp", SimpleImputer(strategy="most_frequent")),
                        ("oh", OneHotEncoder(handle_unknown="ignore", min_frequency=0.005)),
                    ]
                ),
                CATEGORICAL_COLUMNS,
            ),
        ]
    )

    if algo == "hgb":
        model = HistGradientBoostingClassifier(
            max_iter=350, learning_rate=0.07, max_depth=8, l2_regularization=0.1
        )
    elif algo == "xgb":
        try:
            from xgboost import XGBClassifier
        except ImportError:
            print("[train] xgboost not installed, falling back to HGB")
            return _pipeline("hgb")
        model = XGBClassifier(
            n_estimators=400,
            learning_rate=0.07,
            max_depth=8,
            tree_method="hist",
            objective="multi:softprob",
            eval_metric="mlogloss",
            n_jobs=-1,
        )
    elif algo == "rf":
        model = RandomForestClassifier(
            n_estimators=400, max_depth=18, n_jobs=-1, class_weight="balanced"
        )
    else:
        raise ValueError(f"unknown algo: {algo}")

    return Pipeline([("pre", pre), ("clf", model)])


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--data", default=os.getenv("DATA_PATH", "/data/raw/us_accidents.csv"))
    p.add_argument("--out", default=os.getenv("ML_MODEL_PATH", "/app/app/ml/artifacts/severity_model.joblib"))
    p.add_argument("--schema", default=os.getenv("ML_FEATURE_SCHEMA_PATH", "/app/app/ml/artifacts/feature_schema.json"))
    p.add_argument("--algo", default="hgb", choices=["hgb", "xgb", "rf"])
    p.add_argument("--rows", type=int, default=200_000)
    args = p.parse_args()

    df = _load_dataset(args.data, args.rows)
    df = df.dropna(subset=["lat", "lon", "severity", "start_time"]).reset_index(drop=True)
    df["severity"] = df["severity"].astype(int).clip(1, 4)

    X = build_feature_frame(df)
    y = severity_targets(df)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    pipe = _pipeline(args.algo)
    pipe.fit(X_train, y_train)

    proba = pipe.predict_proba(X_test)
    preds = pipe.predict(X_test)
    f1_macro = f1_score(y_test, preds, average="macro")

    try:
        # Multi-class AUC; needs one-vs-rest probabilities
        auc = roc_auc_score(y_test, proba, multi_class="ovr", average="macro")
    except ValueError:
        auc = float("nan")

    print("=== Evaluation ===")
    print(classification_report(y_test, preds, digits=3))
    print(f"Macro F1: {f1_macro:.3f} | Macro AUC (OvR): {auc:.3f}")
    print("Confusion matrix:")
    print(confusion_matrix(y_test, preds))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, args.out)

    schema = {
        "feature_columns": FEATURE_COLUMNS,
        "classes": [int(c) for c in pipe.classes_.tolist()],
        "algo": args.algo,
        "metrics": {"macro_f1": float(f1_macro), "macro_auc_ovr": float(auc)},
        "rows_trained": int(len(X_train)),
    }
    Path(args.schema).parent.mkdir(parents=True, exist_ok=True)
    with open(args.schema, "w") as f:
        json.dump(schema, f, indent=2)

    print(f"[train] saved model -> {args.out}")
    print(f"[train] saved schema -> {args.schema}")


if __name__ == "__main__":
    main()
