from __future__ import annotations

import numpy as np
import pytest

from wfdb_qrs_kit.exceptions import SignalValidationError
from wfdb_qrs_kit.validation import normalize_signal


@pytest.mark.parametrize("dtype", [np.int16, np.int32, np.uint16, np.float16, np.float32, np.float64])
def test_normalize_numeric_dtypes(dtype: type[np.generic]) -> None:
    sig = np.arange(20, dtype=dtype)
    norm = normalize_signal(sig, fs=125, leads=["II"])
    assert norm.data.dtype == np.float64
    assert norm.data.shape == (20, 1)
    assert norm.leads == ["II"]


def test_normalize_axis_one() -> None:
    sig = np.arange(24, dtype=float).reshape(3, 8)
    norm = normalize_signal(sig, fs=250, axis=1, leads=["a", "b", "c"])
    assert norm.data.shape == (8, 3)
    assert norm.leads == ["a", "b", "c"]


def test_normalize_pandas_dataframe_leads() -> None:
    pd = pytest.importorskip("pandas")
    df = pd.DataFrame({"I": [0, 1, 2], "II": [3, 4, 5]})
    norm = normalize_signal(df, fs=125)
    assert norm.leads == ["I", "II"]
    assert norm.data.shape == (3, 2)


def test_normalize_pandas_series_name() -> None:
    pd = pytest.importorskip("pandas")
    series = pd.Series([0.0, 1.0, 0.0], name="V1")
    norm = normalize_signal(series, fs=125)
    assert norm.leads == ["V1"]


def test_nan_policy_raise() -> None:
    with pytest.raises(SignalValidationError, match="NaN"):
        normalize_signal([0.0, np.nan, 1.0], fs=125)


def test_nan_policy_interpolate() -> None:
    norm = normalize_signal([0.0, np.nan, 2.0], fs=125, nan_policy="linear_interpolate")
    assert norm.data[:, 0].tolist() == [0.0, 1.0, 2.0]
    assert norm.metadata["nonfinite_samples_handled"] == 1


@pytest.mark.parametrize(
    "signal",
    [
        np.array([True, False]),
        np.array([1 + 2j]),
        np.array(["a", "b"]),
        np.empty((0, 1)),
        np.zeros((2, 2, 2)),
    ],
)
def test_invalid_signals(signal: np.ndarray) -> None:
    with pytest.raises(SignalValidationError):
        normalize_signal(signal, fs=125)


@pytest.mark.parametrize("fs", [0, -1, np.inf, np.nan])
def test_invalid_fs(fs: float) -> None:
    with pytest.raises(SignalValidationError):
        normalize_signal([0, 1, 2], fs=fs)


def test_duplicate_leads_rejected() -> None:
    with pytest.raises(SignalValidationError, match="unique"):
        normalize_signal(np.zeros((10, 2)), fs=125, leads=["II", "II"])
