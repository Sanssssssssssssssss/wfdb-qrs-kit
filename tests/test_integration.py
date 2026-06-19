from __future__ import annotations

import numpy as np
import pytest

from wfdb_qrs_kit import detect_both

from .conftest import require_real_detectors, synthetic_ecg


@pytest.mark.integration
def test_real_detectors_smoke(tmp_path) -> None:
    require_real_detectors()
    sig = synthetic_ecg(fs=125, seconds=10, leads=2)
    results = detect_both(sig, fs=125, leads=["I", "II"], work_dir=tmp_path, record_id="smoke")
    for detector_results in results.values():
        assert len(detector_results) == 2
        for result in detector_results:
            assert np.all(np.diff(result.samples) > 0)
            assert np.all(result.samples >= 0)
            assert np.all(result.samples < sig.shape[0])
            assert result.count > 0


@pytest.mark.integration
@pytest.mark.parametrize("fs", [125, 200, 250, 360, 500, 1000])
def test_real_detectors_sampling_rates(tmp_path, fs: int) -> None:
    require_real_detectors()
    sig = synthetic_ecg(fs=fs, seconds=10, leads=1)
    results = detect_both(sig, fs=fs, leads=["II"], work_dir=tmp_path, record_id=f"fs_{fs}")
    assert results["wqrs"][0].count > 0
    assert results["eplimited"][0].count > 0
