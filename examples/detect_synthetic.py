from __future__ import annotations

import numpy as np

from wfdb_qrs_kit import detect_both


def synthetic_ecg(fs: int = 125, seconds: int = 10) -> np.ndarray:
    t = np.arange(fs * seconds) / fs
    sig = 0.04 * np.sin(2 * np.pi * 0.33 * t) + 0.02 * np.sin(2 * np.pi * 1.0 * t)
    for beat_sec in np.arange(1.0, seconds, 1.0):
        sig += 1.0 * np.exp(-0.5 * ((t - beat_sec) / 0.018) ** 2)
    return sig


if __name__ == "__main__":
    ecg = synthetic_ecg()
    results = detect_both(ecg, fs=125, leads=["II"])
    for detector, per_lead in results.items():
        print(detector, per_lead[0].samples.tolist())
