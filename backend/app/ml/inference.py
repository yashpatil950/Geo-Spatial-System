"""Risk model inference wrapper.

If no trained model exists on disk, falls back to a deterministic heuristic
based on weather penalty + severity prior. This keeps the streaming pipeline
operational on first boot before `python -m app.ml.train` has run.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np

from .features import build_feature_row, weather_penalty
from ..services.risk_service import RiskService


class RiskModel:
    def __init__(self, model_path: str, schema_path: str) -> None:
        self.model_path = model_path
        self.schema_path = schema_path
        self.model = None
        self.classes_: list[int] = [1, 2, 3, 4]
        self._load()

    def _load(self) -> None:
        if Path(self.model_path).exists() and Path(self.schema_path).exists():
            try:
                self.model = joblib.load(self.model_path)
                with open(self.schema_path) as f:
                    schema = json.load(f)
                self.classes_ = list(schema.get("classes") or [1, 2, 3, 4])
            except Exception as e:  # noqa: BLE001 - we want to fall back broadly
                print(f"[risk] model load failed: {e}; using heuristic")
                self.model = None
        else:
            print(f"[risk] no model at {self.model_path}; using heuristic")

    @property
    def is_loaded(self) -> bool:
        return self.model is not None

    def predict(self, event: dict[str, Any]) -> dict[str, Any]:
        if self.model is None:
            return self._heuristic(event)

        x = build_feature_row(event)
        proba = self.model.predict_proba(x)[0]
        cls = self.classes_
        pred_idx = int(np.argmax(proba))
        predicted_severity = int(cls[pred_idx])

        # Probability of being a high-severity event (3 or 4)
        high_p = float(sum(p for p, c in zip(proba, cls) if c >= 3))
        wp = weather_penalty(event.get("weather_condition"))
        score = RiskService.fuse(
            model_proba=high_p,
            severity_norm=predicted_severity / 4.0,
            weather_penalty=wp,
        )
        return {
            "predicted_severity": predicted_severity,
            "risk_score": float(score),
            "risk_band": RiskService.band(score),
            "class_probabilities": {int(c): float(p) for c, p in zip(cls, proba)},
        }

    def _heuristic(self, event: dict[str, Any]) -> dict[str, Any]:
        sev = int(event.get("severity") or 2)
        wp = weather_penalty(event.get("weather_condition"))
        vis = float(event.get("visibility_mi") or 10.0)
        vis_penalty = 0.0 if vis >= 5 else (5 - vis) / 5 * 0.4
        score = RiskService.fuse(
            model_proba=min(1.0, 0.3 + (sev - 1) * 0.2 + vis_penalty),
            severity_norm=sev / 4.0,
            weather_penalty=wp,
        )
        return {
            "predicted_severity": sev,
            "risk_score": float(score),
            "risk_band": RiskService.band(score),
            "class_probabilities": None,
        }
