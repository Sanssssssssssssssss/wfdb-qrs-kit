from __future__ import annotations

import os
from pathlib import Path

import pytest

from wfdb_qrs_kit.exceptions import DetectorNotFoundError, SourceVerificationError
from wfdb_qrs_kit.install import (
    bin_dir,
    copy_detectors_from_dir,
    detector_status,
    find_executable,
    install_detectors,
    verify_source_checksum,
)


def _touch_exe(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("placeholder", encoding="utf-8")
    path.chmod(0o755)
    return path


def test_find_executable_explicit(tmp_path: Path) -> None:
    exe = _touch_exe(tmp_path / ("wqrs.exe" if os.name == "nt" else "wqrs"))
    assert find_executable("wqrs", explicit=exe) == exe.resolve()


def test_find_executable_cache_dir(tmp_path: Path) -> None:
    exe = _touch_exe(bin_dir(tmp_path) / ("eplimited.exe" if os.name == "nt" else "eplimited"))
    assert find_executable("eplimited", cache_dir=tmp_path) == exe.resolve()


def test_find_executable_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    exe = _touch_exe(tmp_path / ("wqrs.exe" if os.name == "nt" else "wqrs"))
    monkeypatch.setenv("WFDB_QRS_KIT_WQRS_EXE", str(exe))
    assert find_executable("wqrs", cache_dir=tmp_path / "none") == exe.resolve()


def test_find_executable_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WFDB_QRS_KIT_WQRS_EXE", raising=False)
    monkeypatch.delenv("SQI_WQRS_EXE", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    with pytest.raises(DetectorNotFoundError):
        find_executable("wqrs", cache_dir=tmp_path / "cache")


def test_copy_detectors_from_dir_copies_deps(tmp_path: Path) -> None:
    src = tmp_path / "srcbin"
    suffix = ".exe" if os.name == "nt" else ""
    _touch_exe(src / f"wqrs{suffix}")
    _touch_exe(src / f"eplimited{suffix}")
    (src / "wfdb-10.5.dll").write_text("dll", encoding="utf-8")
    copied = copy_detectors_from_dir(src, tmp_path / "cache")
    assert copied["wqrs"] is not None
    assert copied["eplimited"] is not None
    assert (bin_dir(tmp_path / "cache") / "wfdb-10.5.dll").exists()


def test_install_manifest_from_existing_bin(tmp_path: Path) -> None:
    src = tmp_path / "srcbin"
    suffix = ".exe" if os.name == "nt" else ""
    _touch_exe(src / f"wqrs{suffix}")
    _touch_exe(src / f"eplimited{suffix}")
    manifest = install_detectors(
        cache_dir=tmp_path / "cache",
        from_bin_dir=src,
        download=False,
        compile=False,
    )
    assert manifest.executables["wqrs"]
    assert manifest.executables["eplimited"]
    assert "GPL" in manifest.license_note
    assert detector_status(tmp_path / "cache")["executables"]["wqrs"]


def test_verify_source_checksum(tmp_path: Path) -> None:
    p = tmp_path / "x.txt"
    p.write_text("abc", encoding="utf-8")
    verify_source_checksum(p, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    with pytest.raises(SourceVerificationError):
        verify_source_checksum(p, "0" * 64)
