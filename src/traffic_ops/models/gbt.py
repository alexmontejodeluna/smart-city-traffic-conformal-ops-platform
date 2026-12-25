"""Fast pure-NumPy histogram-binned Gradient Boosted Trees Regressor (squared error)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class _Node:
    is_leaf: bool
    value: float = 0.0
    feat: int = -1
    bin_thresh: int = -1
    left: "_Node | None" = None
    right: "_Node | None" = None


class FastBinnedGBTRegressor:
    def __init__(
        self,
        n_estimators: int = 70,
        max_depth: int = 3,
        learning_rate: float = 0.08,
        reg_lambda: float = 5.0,
        min_samples_leaf: int = 45,
        n_bins: int = 64,
        subsample: float = 0.85,
        seed: int = 2026,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.reg_lambda = reg_lambda
        self.min_samples_leaf = min_samples_leaf
        self.n_bins = n_bins
        self.subsample = subsample
        self.seed = seed
        self.base_score_: float = 0.0
        self.bin_edges_: list[np.ndarray] = []
        self.trees_: list[_Node] = []

    def _fit_bins(self, X: np.ndarray) -> None:
        qs = np.linspace(0.0, 1.0, self.n_bins + 1)[1:-1]
        self.bin_edges_ = [np.unique(np.quantile(X[:, j], qs)) for j in range(X.shape[1])]

    def _bin(self, X: np.ndarray) -> np.ndarray:
        n, p = X.shape
        B = np.empty((n, p), dtype=np.uint8)
        for j in range(p):
            e = self.bin_edges_[j]
            B[:, j] = 0 if e.size == 0 else np.searchsorted(e, X[:, j], side="right").astype(np.uint8)
        return B

    def _build(self, B: np.ndarray, resid: np.ndarray, idx: np.ndarray, depth: int) -> _Node:
        s_tot = float(np.sum(resid[idx]))
        n_tot = int(idx.size)
        val = s_tot / (n_tot + self.reg_lambda)
        if depth >= self.max_depth or n_tot < 2 * self.min_samples_leaf:
            return _Node(is_leaf=True, value=val)
        base = (s_tot * s_tot) / (n_tot + self.reg_lambda)
        best_gain, best_f, best_b = 1e-3, -1, -1
        rs = resid[idx]
        for j in range(B.shape[1]):
            nb = self.bin_edges_[j].size + 1
            if nb <= 1:
                continue
            bj = B[idx, j]
            sh = np.bincount(bj, weights=rs, minlength=nb)
            ch = np.bincount(bj, minlength=nb)
            sl, cl = np.cumsum(sh)[:-1], np.cumsum(ch)[:-1]
            cr = n_tot - cl
            valid = (cl >= self.min_samples_leaf) & (cr >= self.min_samples_leaf)
            if not np.any(valid):
                continue
            sr = s_tot - sl
            gain = (sl * sl) / (cl + self.reg_lambda) + (sr * sr) / (cr + self.reg_lambda) - base
            gain = np.where(valid, gain, -1.0)
            k = int(np.argmax(gain))
            if float(gain[k]) > best_gain:
                best_gain, best_f, best_b = float(gain[k]), j, k
        if best_f < 0:
            return _Node(is_leaf=True, value=val)
        mask = B[idx, best_f] <= best_b
        li, ri = idx[mask], idx[~mask]
        if li.size < self.min_samples_leaf or ri.size < self.min_samples_leaf:
            return _Node(is_leaf=True, value=val)
        return _Node(
            is_leaf=False, feat=best_f, bin_thresh=best_b,
            left=self._build(B, resid, li, depth + 1),
            right=self._build(B, resid, ri, depth + 1),
        )

    def _pred_tree(self, node: _Node, B: np.ndarray, idx: np.ndarray, out: np.ndarray) -> None:
        if node.is_leaf:
            out[idx] += node.value
            return
        m = B[idx, node.feat] <= node.bin_thresh
        assert node.left is not None and node.right is not None
        if np.any(m):
            self._pred_tree(node.left, B, idx[m], out)
        if np.any(~m):
            self._pred_tree(node.right, B, idx[~m], out)

    def fit(self, X: np.ndarray, y: np.ndarray) -> "FastBinnedGBTRegressor":
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        n = X.shape[0]
        self.base_score_ = float(np.mean(y))
        self._fit_bins(X)
        B = self._bin(X)
        pred = np.full(n, self.base_score_, dtype=np.float64)
        rng = np.random.default_rng(self.seed)
        all_idx = np.arange(n, dtype=np.int64)
        n_sub = max(int(self.subsample * n), min(n, 256))
        self.trees_ = []
        for _ in range(self.n_estimators):
            resid = y - pred
            idx = rng.choice(all_idx, size=n_sub, replace=False) if n_sub < n else all_idx
            t = self._build(B, resid, idx, 0)
            self.trees_.append(t)
            step = np.zeros(n, dtype=np.float64)
            self._pred_tree(t, B, all_idx, step)
            pred += self.learning_rate * step
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        B = self._bin(np.asarray(X, dtype=np.float64))
        n = B.shape[0]
        pred = np.full(n, self.base_score_, dtype=np.float64)
        all_idx = np.arange(n, dtype=np.int64)
        for t in self.trees_:
            step = np.zeros(n, dtype=np.float64)
            self._pred_tree(t, B, all_idx, step)
            pred += self.learning_rate * step
        return np.clip(pred, 0.0, None)
