from __future__ import annotations

import json
from pathlib import Path

import pytest

from wfdb_qrs_kit import detect_both

from .conftest import require_real_detectors, synthetic_ecg


@pytest.mark.alignment
def test_synthetic_alignment_golden(tmp_path: Path) -> None:
    require_real_detectors()
    fixture = Path(__file__).parent / "fixtures" / "alignment_golden.json"
    if not fixture.exists():
        pytest.skip("alignment golden fixture has not been generated yet")
    golden = json.loads(fixture.read_text(encoding="utf-8"))
    sig = synthetic_ecg(fs=golden["fs"], seconds=golden["seconds"], leads=golden["leads"])
    lead_names = [f"L{i}" for i in range(golden["leads"])]
    out = detect_both(sig, fs=golden["fs"], leads=lead_names, work_dir=tmp_path, record_id="golden")
    for detector, expected in golden["detectors"].items():
        got = [r.samples.astype(int).tolist() for r in out[detector]]
        assert got == expected


@pytest.mark.alignment
def test_eplimited_warmup_regression(tmp_path: Path) -> None:
    require_real_detectors()
    sig = synthetic_ecg(fs=125, seconds=10, leads=1)
    no_warmup = detect_both(
        sig,
        fs=125,
        leads=["II"],
        work_dir=tmp_path,
        record_id="warm0",
        eplimited_warmup_sec=0.0,
    )["eplimited"][0]
    with_warmup = detect_both(
        sig,
        fs=125,
        leads=["II"],
        work_dir=tmp_path,
        record_id="warm8",
        eplimited_warmup_sec=8.0,
    )["eplimited"][0]
    assert with_warmup.count >= no_warmup.count
    assert with_warmup.count > 0
