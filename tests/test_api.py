from __future__ import annotations

from pathlib import Path

import numpy as np

import wfdb_qrs_kit.detectors as detectors
from wfdb_qrs_kit import detect_both, detect_eplimited, detect_many, detect_wqrs


def test_detect_wqrs_api_mocked(monkeypatch: object, fake_executable: Path) -> None:
    monkeypatch.setattr(detectors, "find_executable", lambda *args, **kwargs: fake_executable)  # type: ignore[attr-defined]
    monkeypatch.setattr(
        detectors,
        "run_detector_on_record",
        lambda **kwargs: ([np.array([5, 10], dtype=np.int64), np.array([6], dtype=np.int64)], {"mocked": True}),
    )  # type: ignore[attr-defined]

    results = detect_wqrs(np.zeros((20, 2)), fs=125, leads=["I", "II"])
    assert [r.lead_name for r in results] == ["I", "II"]
    assert results[0].samples.tolist() == [5, 10]
    assert results[0].metadata["mocked"] is True
    assert results[0].metadata["executable"] == str(fake_executable)


def test_detect_eplimited_api_mocked(monkeypatch: object, fake_executable: Path) -> None:
    seen: dict[str, float] = {}

    def fake_run(**kwargs):
        seen["warmup_sec"] = kwargs["warmup_sec"]
        return [np.array([1], dtype=np.int64)], {"mocked": True}

    monkeypatch.setattr(detectors, "find_executable", lambda *args, **kwargs: fake_executable)  # type: ignore[attr-defined]
    monkeypatch.setattr(detectors, "run_detector_on_record", fake_run)  # type: ignore[attr-defined]
    result = detect_eplimited(np.zeros(20), fs=125, leads=["II"], warmup_sec=3.0)
    assert result[0].detector == "eplimited"
    assert seen["warmup_sec"] == 3.0


def test_detect_many_and_both_mocked(monkeypatch: object, fake_executable: Path) -> None:
    monkeypatch.setattr(detectors, "find_executable", lambda *args, **kwargs: fake_executable)  # type: ignore[attr-defined]
    monkeypatch.setattr(
        detectors,
        "run_detector_on_record",
        lambda **kwargs: ([np.array([1, 2], dtype=np.int64)], {"detector": kwargs["detector_name"]}),
    )  # type: ignore[attr-defined]
    many = detect_many(np.zeros(20), fs=125, detectors=("wqrs",))
    both = detect_both(np.zeros(20), fs=125)
    assert sorted(both) == ["eplimited", "wqrs"]
    assert sorted(many) == ["wqrs"]
    assert both["eplimited"][0].metadata["detector"] == "eplimited"
