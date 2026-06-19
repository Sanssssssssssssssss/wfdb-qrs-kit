from __future__ import annotations

from pathlib import Path

import numpy as np

import wfdb_qrs_kit._backend as backend


def test_safe_record_name() -> None:
    assert backend.safe_record_name("abc/def gh") == "abc_def_gh"
    assert backend.safe_record_name("!!!").startswith("record_")


def test_prepend_warmup_repeats_short_signal() -> None:
    sig = np.array([[1.0], [2.0], [3.0]])
    out, offset = backend.prepend_warmup(sig, 5)
    assert offset == 5
    assert out.shape == (8, 1)
    assert out[:5, 0].tolist() == [1.0, 2.0, 3.0, 1.0, 2.0]


def test_run_detector_warmup_mapping(
    monkeypatch: object,
    tmp_path: Path,
    fake_executable: Path,
) -> None:
    calls: list[list[str]] = []

    def fake_run_command(executable: Path, args: list[str], cwd: Path, *, timeout_sec: float | None) -> None:
        calls.append(args)

    def fake_read_ann_samples(tmp_dir: Path, record_name: str, annotator: str) -> np.ndarray:
        return np.array([2, 1000, 1005, 1010], dtype=np.int64)

    monkeypatch.setattr(backend, "run_command", fake_run_command)  # type: ignore[attr-defined]
    monkeypatch.setattr(backend, "read_ann_samples", fake_read_ann_samples)  # type: ignore[attr-defined]
    sig = np.zeros((20, 2), dtype=float)
    samples, meta = backend.run_detector_on_record(
        detector_name="eplimited",
        annotator="epl",
        executable=fake_executable,
        data=sig,
        fs=125,
        record_id="warmup",
        work_dir=tmp_path,
        warmup_sec=8.0,
    )
    assert len(calls) == 2
    assert meta["warmup_samples"] == 1000
    assert samples[0].tolist() == [0, 5, 10]
    assert samples[1].tolist() == [0, 5, 10]
