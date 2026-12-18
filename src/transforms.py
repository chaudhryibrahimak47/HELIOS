"""Training-fitted skew-aware preprocessing transformers."""

import numpy as np
from scipy.stats import skew
from sklearn.base import BaseEstimator, TransformerMixin


class SkewAwareScaler(BaseEstimator, TransformerMixin):
    """Apply signed log compression to heavily skewed continuous columns, then z-scale.

    All skewness flags, robust log scales, means and standard deviations are fitted
    strictly on training rows. Binary/indicator columns are left uncompressed.
    """

    def __init__(self, skew_threshold=1.5, clip_std=None):
        self.skew_threshold = skew_threshold
        self.clip_std = clip_std

    def _to_array(self, X):
        return np.asarray(X, dtype=np.float64)

    def _compress(self, arr):
        out = arr.copy()
        idx = np.flatnonzero(self.skew_mask_)
        if idx.size:
            scaled = np.abs(out[:, idx]) / self.log_scale_[idx]
            out[:, idx] = np.sign(out[:, idx]) * np.log1p(scaled)
        return out

    def fit(self, X, y=None):
        arr = self._to_array(X)
        n_samples, n_features = arr.shape
        self.n_samples_seen_ = n_samples
        self.n_features_in_ = n_features
        self.skew_mask_ = np.zeros(n_features, dtype=bool)
        self.log_scale_ = np.ones(n_features, dtype=np.float64)
        self.raw_skew_ = np.zeros(n_features, dtype=np.float64)

        for j in range(n_features):
            col = arr[:, j]
            finite = col[np.isfinite(col)]
            if finite.size < 10:
                continue
            uniq = np.unique(finite)
            # Skip constant or binary/indicator columns
            if uniq.size <= 2:
                continue
            s = float(skew(finite, bias=False))
            self.raw_skew_[j] = s if np.isfinite(s) else 0.0
            if np.isfinite(s) and abs(s) > self.skew_threshold:
                nonzero = np.abs(finite[finite != 0])
                scale = float(np.median(nonzero)) if nonzero.size else 1.0
                if not np.isfinite(scale) or scale <= 0:
                    scale = 1.0
                self.skew_mask_[j] = True
                self.log_scale_[j] = scale

        compressed = self._compress(arr)
        self.mean_ = np.nanmean(compressed, axis=0)
        self.mean_ = np.where(np.isfinite(self.mean_), self.mean_, 0.0)
        self.var_ = np.nanvar(compressed, axis=0)
        self.var_ = np.where(np.isfinite(self.var_) & (self.var_ > 0), self.var_, 1.0)
        self.scale_ = np.sqrt(self.var_)
        return self

    def transform(self, X):
        arr = self._to_array(X)
        compressed = self._compress(arr)
        z = (compressed - self.mean_) / self.scale_
        if self.clip_std is not None:
            z = np.clip(z, -self.clip_std, self.clip_std)
        return z
