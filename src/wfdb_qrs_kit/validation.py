from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

from .exceptions import SignalValidationError

NanPolicy = Literal["raise", "linear_interpolate"]


@dataclass(frozen=True)
class NormalizedSignal:
    data: np.ndarray
    leads: list[str]
    fs: float
    metadata: dict[str, Any]


def _pandas_leads(signal: Any, ndim: int, axis: int) -> list[str] | None:
    columns = getattr(signal, "columns", None)
    name = getattr(signal, "name", None)
    if ndim == 1 and name is not None:
        return [str(name)]
    if ndim == 2 and columns is not None and axis in (0, -2):
        return [str(c) for c in list(columns)]
    return None


def _validate_fs(fs: float | int) -> float:
    try:
        value = float(fs)
    except Exception as exc:  # pragma: no cover - defensive
        raise SignalValidationError(f"fs must be a positive finite number, got {fs!r}") from exc
    if not np.isfinite(value) or value <= 0:
        raise SignalValidationError(f"fs must be a positive finite number, got {fs!r}")
    return value


def _validate_dtype(arr: np.ndarray) -> None:
    if arr.dtype == np.dtype("bool") or np.issubdtype(arr.dtype, np.bool_):
        raise SignalValidationError("boolean ECG signals are not supported")
    if np.issubdtype(arr.dtype, np.complexfloating):
        raise SignalValidationError("complex ECG signals are not supported")
    if arr.dtype.kind in {"O", "U", "S", "V"}:
        raise SignalValidationError(f"non-numeric ECG dtype is not supported: {arr.dtype}")
    if not np.issubdtype(arr.dtype, np.number):
        raise SignalValidationError(f"ECG signal must be numeric, got dtype {arr.dtype}")


def _interpolate_nonfinite(data: np.ndarray) -> tuple[np.ndarray, int]:
    out = data.copy()
    total = 0
    x = np.arange(out.shape[0])
    for col in range(out.shape[1]):
        y = out[:, col]
        ok = np.isfinite(y)
        bad_count = int((~ok).sum())
        if bad_count == 0:
            continue
        if ok.sum() < 2:
            raise SignalValidationError(
                f"lead {col} has fewer than two finite samples; cannot interpolate"
            )
        out[:, col] = np.interp(x, x[ok], y[ok])
        total += bad_count
    return out, total


def _normalize_leads(leads: list[str] | tuple[str, ...] | None, n_leads: int) -> list[str]:
    if leads is None:
        return [f"lead_{i}" for i in range(n_leads)]
    out = [str(x) for x in leads]
    if len(out) != n_leads:
        raise SignalValidationError(f"lead count mismatch: got {len(out)} names for {n_leads} leads")
    if len(set(out)) != len(out):
        raise SignalValidationError("lead names must be unique")
    if any(not name for name in out):
        raise SignalValidationError("lead names must be non-empty")
    return out


def normalize_signal(
    signal: Any,
    *,
    fs: float | int,
    leads: list[str] | tuple[str, ...] | None = None,
    axis: int = 0,
    nan_policy: NanPolicy = "raise",
) -> NormalizedSignal:
    """Normalize ECG-like input into a contiguous `(samples, leads)` float64 array."""

    fs_value = _validate_fs(fs)
    arr = np.asarray(signal)
    inferred_leads = _pandas_leads(signal, arr.ndim, axis)
    _validate_dtype(arr)

    if arr.ndim == 1:
        data = arr.reshape(-1, 1)
    elif arr.ndim == 2:
        if axis in (0, -2):
            data = arr
        elif axis in (1, -1):
            data = arr.T
        else:
            raise SignalValidationError("axis must be 0 or 1 for 2D ECG signals")
    else:
        raise SignalValidationError(f"ECG signal must be 1D or 2D, got shape {arr.shape}")

    if data.shape[0] == 0:
        raise SignalValidationError("ECG signal has no samples")
    if data.shape[1] == 0:
        raise SignalValidationError("ECG signal has no leads")

    data64 = np.ascontiguousarray(data, dtype=np.float64)
    nonfinite_count = int((~np.isfinite(data64)).sum())
    if nonfinite_count:
        if nan_policy == "raise":
            raise SignalValidationError(
                f"ECG signal contains {nonfinite_count} NaN or infinite samples"
            )
        if nan_policy == "linear_interpolate":
            data64, nonfinite_count = _interpolate_nonfinite(data64)
        else:
            raise SignalValidationError(f"unknown nan_policy: {nan_policy!r}")

    names = _normalize_leads(list(leads) if leads is not None else inferred_leads, data64.shape[1])
    return NormalizedSignal(
        data=data64,
        leads=names,
        fs=fs_value,
        metadata={
            "input_shape": tuple(int(x) for x in arr.shape),
            "normalized_shape": tuple(int(x) for x in data64.shape),
            "axis": int(axis),
            "nan_policy": nan_policy,
            "nonfinite_samples_handled": int(nonfinite_count if nan_policy != "raise" else 0),
        },
    )
