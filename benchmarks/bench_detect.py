from __future__ import annotations

import numpy as np
import pytest

from wfdb_qrs_kit import detect_both
from wfdb_qrs_kit.exceptions import DetectorNotFoundError
from wfdb_qrs_kit.install import find_executable


def synthetic_ecg(fs: int = 125, seconds: int = 10, leads: int = 12) -> np.ndarray:
    t = np.arange(fs * seconds) / fs
    sig = 0.03 * np.sin(2 * np.pi * 0.33 * t)
    for beat_sec in np.arange(1.0, seconds, 1.0):
        sig += np.exp(-0.5 * ((t - beat_sec) / 0.018) ** 2)
    return np.repeat(sig[:, None], leads, axis=1)


def test_benchmark_detect_both_12lead(benchmark: pytest.MonkeyPatch) -> None:
    try:
        find_executable("wqrs")
        find_executable("eplimited")
    except DetectorNotFoundError:
        pytest.skip("real detector executables are not available")

    sig = synthetic_ecg()
    leads = [f"L{i}" for i in range(sig.shape[1])]

    def run() -> None:
        detect_both(sig, fs=125, leads=leads)

    benchmark(run)
