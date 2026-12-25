"""Closed-form L2 Ridge Regression with exact additive vehicle/h attribution."""

from __future__ import annotations

import numpy as np


class L2RidgeRegressor:
    def __init__(self, alpha: float = 10.0) -> None:
        self.alpha = alpha
        self.coef_: np.ndarray | None = None
        self.intercept_: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> "L2RidgeRegressor":
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        n, p = X.shape
        Xb = np.hstack([np.ones((n, 1), dtype=np.float64), X])
        reg = np.diag([0.0] + [self.alpha] * p)
        beta = np.linalg.solve(Xb.T @ Xb + reg, Xb.T @ y)
        self.intercept_ = float(beta[0])
        self.coef_ = beta[1:].copy()
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.coef_ is not None
        return np.clip(np.asarray(X, dtype=np.float64) @ self.coef_ + self.intercept_, 0.0, None)

    def explain_row(self, x_scaled: np.ndarray) -> tuple[float, np.ndarray]:
        assert self.coef_ is not None
        return float(self.intercept_), np.asarray(x_scaled, dtype=np.float64) * self.coef_
