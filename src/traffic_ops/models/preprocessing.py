"""Train-only standard scaler for causal traffic features."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class TrainOnlyStandardScaler:
    means: np.ndarray | None = None
    stds: np.ndarray | None = None

    def fit(self, X: np.ndarray) -> "TrainOnlyStandardScaler":
        X = np.asarray(X, dtype=np.float64)
        self.means = np.mean(X, axis=0)
        s = np.std(X, axis=0)
        self.stds = np.where(s < 1e-6, 1.0, s)
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        assert self.means is not None and self.stds is not None
        return (np.asarray(X, dtype=np.float64) - self.means) / self.stds

    def to_dict(self) -> dict[str, Any]:
        assert self.means is not None and self.stds is not None
        return {"means": [round(float(v), 5) for v in self.means], "stds": [round(float(v), 5) for v in self.stds]}
