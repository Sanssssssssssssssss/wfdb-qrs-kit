from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any, Literal

from ._backend import run_detector_on_record
from .install import find_executable
from .types import DetectionResult
from .validation import NanPolicy, normalize_signal

DetectorName = Literal["wqrs", "eplimited"]


def _result_list(
    *,
    samples_by_lead: list[Any],
    detector: str,
    fs: float,
    leads: list[str],
    base_metadata: dict[str, Any],
) -> list[DetectionResult]:
    return [
        DetectionResult(
            samples=samples,
            detector=detector,
            fs=fs,
            lead_name=lead,
            metadata={**base_metadata, "lead_index": i},
        )
        for i, (lead, samples) in enumerate(zip(leads, samples_by_lead, strict=True))
    ]


def detect_wqrs(
    signal: Any,
    *,
    fs: float | int,
    leads: list[str] | tuple[str, ...] | None = None,
    axis: int = 0,
    executable: str | Path | None = None,
    cache_dir: str | Path | None = None,
    work_dir: str | Path | None = None,
    nan_policy: NanPolicy = "raise",
    record_id: str | None = None,
    timeout_sec: float | None = 60.0,
) -> list[DetectionResult]:
    """Run the WFDB `wqrs` detector on one or more ECG leads."""

    norm = normalize_signal(signal, fs=fs, leads=leads, axis=axis, nan_policy=nan_policy)
    exe = find_executable("wqrs", explicit=executable, cache_dir=cache_dir)
    samples, meta = run_detector_on_record(
        detector_name="wqrs",
        annotator="wqrs",
        executable=exe,
        data=norm.data,
        fs=norm.fs,
        record_id=record_id,
        work_dir=work_dir,
        warmup_sec=0.0,
        timeout_sec=timeout_sec,
    )
    return _result_list(
        samples_by_lead=samples,
        detector="wqrs",
        fs=norm.fs,
        leads=norm.leads,
        base_metadata={
            **norm.metadata,
            **meta,
            "executable": str(exe),
        },
    )


def detect_eplimited(
    signal: Any,
    *,
    fs: float | int,
    leads: list[str] | tuple[str, ...] | None = None,
    axis: int = 0,
    executable: str | Path | None = None,
    cache_dir: str | Path | None = None,
    work_dir: str | Path | None = None,
    nan_policy: NanPolicy = "raise",
    record_id: str | None = None,
    warmup_sec: float = 8.0,
    timeout_sec: float | None = 60.0,
) -> list[DetectionResult]:
    """Run the EP Limited / Hamilton detector on one or more ECG leads."""

    norm = normalize_signal(signal, fs=fs, leads=leads, axis=axis, nan_policy=nan_policy)
    exe = find_executable("eplimited", explicit=executable, cache_dir=cache_dir)
    samples, meta = run_detector_on_record(
        detector_name="eplimited",
        annotator="epl",
        executable=exe,
        data=norm.data,
        fs=norm.fs,
        record_id=record_id,
        work_dir=work_dir,
        warmup_sec=warmup_sec,
        timeout_sec=timeout_sec,
    )
    return _result_list(
        samples_by_lead=samples,
        detector="eplimited",
        fs=norm.fs,
        leads=norm.leads,
        base_metadata={
            **norm.metadata,
            **meta,
            "executable": str(exe),
        },
    )


def detect_both(
    signal: Any,
    *,
    fs: float | int,
    leads: list[str] | tuple[str, ...] | None = None,
    axis: int = 0,
    wqrs_executable: str | Path | None = None,
    eplimited_executable: str | Path | None = None,
    cache_dir: str | Path | None = None,
    work_dir: str | Path | None = None,
    nan_policy: NanPolicy = "raise",
    record_id: str | None = None,
    eplimited_warmup_sec: float = 8.0,
    timeout_sec: float | None = 60.0,
) -> dict[str, list[DetectionResult]]:
    """Run both supported paper-era QRS detectors on the same ECG signal."""

    return {
        "wqrs": detect_wqrs(
            signal,
            fs=fs,
            leads=leads,
            axis=axis,
            executable=wqrs_executable,
            cache_dir=cache_dir,
            work_dir=work_dir,
            nan_policy=nan_policy,
            record_id=record_id,
            timeout_sec=timeout_sec,
        ),
        "eplimited": detect_eplimited(
            signal,
            fs=fs,
            leads=leads,
            axis=axis,
            executable=eplimited_executable,
            cache_dir=cache_dir,
            work_dir=work_dir,
            nan_policy=nan_policy,
            record_id=record_id,
            warmup_sec=eplimited_warmup_sec,
            timeout_sec=timeout_sec,
        ),
    }


def detect_many(
    signal: Any,
    *,
    fs: float | int,
    detectors: Iterable[DetectorName] = ("wqrs", "eplimited"),
    leads: list[str] | tuple[str, ...] | None = None,
    axis: int = 0,
    executables: dict[str, str | Path] | None = None,
    cache_dir: str | Path | None = None,
    work_dir: str | Path | None = None,
    nan_policy: NanPolicy = "raise",
    record_id: str | None = None,
    eplimited_warmup_sec: float = 8.0,
    timeout_sec: float | None = 60.0,
) -> dict[str, list[DetectionResult]]:
    """Run an ordered collection of detector names and return results by detector."""

    exe = executables or {}
    out: dict[str, list[DetectionResult]] = {}
    for detector in detectors:
        if detector == "wqrs":
            out["wqrs"] = detect_wqrs(
                signal,
                fs=fs,
                leads=leads,
                axis=axis,
                executable=exe.get("wqrs"),
                cache_dir=cache_dir,
                work_dir=work_dir,
                nan_policy=nan_policy,
                record_id=record_id,
                timeout_sec=timeout_sec,
            )
        elif detector == "eplimited":
            out["eplimited"] = detect_eplimited(
                signal,
                fs=fs,
                leads=leads,
                axis=axis,
                executable=exe.get("eplimited"),
                cache_dir=cache_dir,
                work_dir=work_dir,
                nan_policy=nan_policy,
                record_id=record_id,
                warmup_sec=eplimited_warmup_sec,
                timeout_sec=timeout_sec,
            )
        else:
            raise ValueError(f"unsupported detector: {detector!r}")
    return out
