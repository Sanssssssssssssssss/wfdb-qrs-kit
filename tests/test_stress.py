from __future__ import annotations

import concurrent.futures
import os
from pathlib import Path

import pytest

from wfdb_qrs_kit import detect_both

from .conftest import require_real_detectors, synthetic_ecg


@pytest.mark.stress
def test_parallel_real_detector_stress(tmp_path: Path) -> None:
    if os.environ.get("WFDB_QRS_KIT_RUN_STRESS") != "1":
        pytest.skip("set WFDB_QRS_KIT_RUN_STRESS=1 to run external-detector stress tests")
    require_real_detectors()
    sig = synthetic_ecg(fs=125, seconds=10, leads=12)
    leads = [f"L{i}" for i in range(12)]

    def one_run(i: int) -> tuple[int, int]:
        out = detect_both(sig, fs=125, leads=leads, work_dir=tmp_path, record_id=f"stress_{i}")
        return out["wqrs"][0].count, out["eplimited"][0].count

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        counts = list(pool.map(one_run, range(200)))

    assert len(counts) == 200
    assert all(a > 0 and b > 0 for a, b in counts)
    leftovers = [p for p in tmp_path.iterdir() if p.name.startswith("wfdb_qrs_kit_")]
    assert leftovers == []
