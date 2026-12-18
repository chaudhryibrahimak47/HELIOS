"""Window-local features from trusted, historical magnetic measurements."""

import warnings

import numpy as np

from .common import config

PARAMETERS = tuple(config("dataset")["magnetic"])
DISPLAY_PARAMETERS = tuple(config("dataset").get("display_magnetic", PARAMETERS[:8]))
GEO_PARAMETERS = tuple(config("dataset").get("geo", ["HC_ANGLE"]))
SEQUENCE = tuple(config("dataset")["sequence"])
STATS = {
    "mean": "Arithmetic mean of eligible samples",
    "median": "50th percentile of eligible samples",
    "std": "Population standard deviation",
    "min": "Smallest eligible value",
    "max": "Largest eligible value",
    "range": "Maximum minus minimum",
    "iqr": "75th percentile minus 25th percentile",
    "slope": "Least-squares slope against elapsed hours",
    "change": "Last eligible value minus first eligible value",
    "last": "Last eligible value",
    "volatility": "Mean absolute difference across adjacent eligible cadence pairs",
    "max_step": "Largest absolute difference across adjacent eligible cadence pairs",
    "missing": "Fraction of cadence slots with no eligible measurement",
}
WINDOW_QUALITY_FEATURES = (
    "window__missing_rate",
    "window__quality_nonzero_rate",
    "HC_ANGLE__mean",
    "HC_ANGLE__max",
)
FEATURES = tuple(f"{p}__{stat}" for p in PARAMETERS for stat in STATS)
STATES = tuple(f"{p}__segment{i}" for p in SEQUENCE for i in range(4))
CONVENTIONAL = [name for name in FEATURES if not name.endswith("__missing")] + list(WINDOW_QUALITY_FEATURES)


def _fast_nanquantiles(values, qs):
    """Exact linear-interpolation quantiles ignoring NaNs via vectorized sort along axis=1."""
    finite = np.isfinite(values)
    count = finite.sum(axis=1)
    # NaNs sort to the end along axis=1 in NumPy.
    ordered = np.sort(values, axis=1)
    slots = values.shape[1]
    out = []
    empty = count == 0
    safe_c = np.maximum(count - 1, 0)
    for q in qs:
        pos = safe_c * q
        lo_i = np.floor(pos).astype(np.intp)
        hi_i = np.minimum(np.ceil(pos).astype(np.intp), slots - 1)
        frac = pos - lo_i
        lo_v = np.take_along_axis(ordered, lo_i[:, None, :], axis=1)[:, 0, :]
        hi_v = np.take_along_axis(ordered, hi_i[:, None, :], axis=1)[:, 0, :]
        res = lo_v + frac * (hi_v - lo_v)
        res[empty] = np.nan
        out.append(res)
    return out


def window_features(values, cadence_minutes=12):
    """Input is window × regular time slot × parameter, with NaN gaps."""
    finite = np.isfinite(values)
    values = np.where(finite, values, np.nan)
    count = finite.sum(axis=1)
    ticks = np.arange(values.shape[1])[None, :, None] * cadence_minutes / 60
    first = np.take_along_axis(values, finite.argmax(axis=1)[:, None], axis=1)[:, 0]
    last_index = values.shape[1] - 1 - finite[:, ::-1].argmax(axis=1)
    last = np.take_along_axis(values, last_index[:, None], axis=1)[:, 0]
    with warnings.catch_warnings(), np.errstate(divide="ignore", invalid="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        warnings.simplefilter("ignore", FutureWarning)
        mean = np.nanmean(values, axis=1)
        time_mean = np.where(finite, ticks, 0).sum(axis=1) / count
        centered = ticks - time_mean[:, None]
        slope = np.nansum(centered * (values - mean[:, None]), axis=1)
        slope /= np.where(finite, centered ** 2, 0).sum(axis=1)
        lo, median, hi = _fast_nanquantiles(values, (0.25, 0.5, 0.75))
        minimum, maximum = np.nanmin(values, axis=1), np.nanmax(values, axis=1)
        step = np.abs(np.diff(values, axis=1))
        stats = (
            mean, median, np.nanstd(values, axis=1), minimum, maximum, maximum - minimum,
            hi - lo, slope, last - first, last, np.nanmean(step, axis=1),
            np.nanmax(step, axis=1), 1 - count / values.shape[1],
        )
        seq_idx = [PARAMETERS.index(p) for p in SEQUENCE]
        seq_vals = values[:, :, seq_idx]
        states = np.stack([
            _fast_nanquantiles(segment, (0.5,))[0]
            for segment in np.array_split(seq_vals, 4, axis=1)
        ], axis=2).reshape(len(values), -1)
    return np.stack(stats, axis=2).reshape(len(values), -1), states
