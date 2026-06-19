from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from wfdb_qrs_kit.exceptions import DetectorNotFoundError
from wfdb_qrs_kit.install import find_executable


def synthetic_ecg(fs: int = 125, seconds: int = 10, leads: int = 1) -> np.ndarray:
    t = np.arange(fs * seconds, dtype=np.float64) / fs
    sig = 0.04 * np.sin(2 * np.pi * 0.33 * t) + 0.02 * np.sin(2 * np.pi * 1.0 * t)
    for beat_sec in np.arange(1.0, seconds, 1.0):
        sig += 1.0 * np.exp(-0.5 * ((t - beat_sec) / 0.018) ** 2)
    if leads == 1:
        return sig
    return np.repeat(sig[:, None], leads, axis=1)


@pytest.fixture
def fake_executable(tmp_path: Path) -> Path:
    exe = tmp_path / ("fake.exe" if os.name == "nt" else "fake")
    exe.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    exe.chmod(0o755)
    return exe


@pytest.fixture
def real_detector_cache(tmp_path: Path) -> Path | None:
    try:
        find_executable("wqrs")
        find_executable("eplimited")
    except DetectorNotFoundError:
        return None
    return tmp_path


def require_real_detectors() -> tuple[Path, Path]:
    try:
        return find_executable("wqrs"), find_executable("eplimited")
    except DetectorNotFoundError as exc:
        pytest.skip(str(exc))
