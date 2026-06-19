from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from platformdirs import user_cache_dir

from .exceptions import DetectorNotFoundError, SourceVerificationError

WFDB_WQRS_URL = "https://physionet.org/files/wfdb/10.7.0/app/wqrs.c"
ECGKIT_BASE_URL = "https://physionet.org/files/ecgkit/1.0/common/eplimited/src"
EPLIMITED_FILES = [
    "eplimited.c",
    "qrsdet.h",
    "qrsdet.c",
    "qrsdet2.c",
    "qrsfilt.c",
    "bdac.c",
    "bdac.h",
    "analbeat.c",
    "analbeat.h",
    "match.c",
    "match.h",
    "rythmchk.c",
    "rythmchk.h",
    "classify.c",
    "postclas.c",
    "postclas.h",
    "noisechk.c",
    "inputs.h",
]


@dataclass(frozen=True)
class DetectorSource:
    name: str
    url: str
    path: str
    sha256: str
    license_note: str


@dataclass(frozen=True)
class InstallManifest:
    cache_dir: str
    bin_dir: str
    created_at_utc: str
    platform: str
    sources: list[DetectorSource]
    executables: dict[str, str | None]
    build_commands: list[list[str]]
    license_note: str

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


def default_cache_dir() -> Path:
    return Path(user_cache_dir("wfdb-qrs-kit", appauthor=False))


def bin_dir(cache_dir: str | Path | None = None) -> Path:
    root = default_cache_dir() if cache_dir is None else Path(cache_dir)
    return root / "bin"


def manifest_path(cache_dir: str | Path | None = None) -> Path:
    root = default_cache_dir() if cache_dir is None else Path(cache_dir)
    return root / "detector_manifest.json"


def _exe_name(name: str) -> str:
    return f"{name}.exe" if os.name == "nt" else name


def _candidate_names(name: str) -> list[str]:
    if os.name == "nt":
        return [f"{name}.exe", name]
    return [name, f"{name}.exe"]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_executable(
    name: Literal["wqrs", "eplimited"],
    *,
    explicit: str | Path | None = None,
    cache_dir: str | Path | None = None,
) -> Path:
    env_keys = [
        f"WFDB_QRS_KIT_{name.upper()}_EXE",
        f"SQI_{name.upper()}_EXE",
    ]
    candidates: list[str | Path | None] = [explicit]
    candidates.extend(os.environ.get(k) for k in env_keys)
    for candidate_name in _candidate_names(name):
        candidates.append(bin_dir(cache_dir) / candidate_name)
    candidates.append(shutil.which(name))
    if os.name == "nt":
        candidates.append(shutil.which(f"{name}.exe"))

    for candidate in candidates:
        if not candidate:
            continue
        path = Path(str(candidate)).expanduser()
        if path.exists() and path.is_file():
            return path.resolve()

    details = ", ".join(env_keys)
    raise DetectorNotFoundError(
        f"could not find detector executable {name!r}; pass explicit path, set {details}, "
        f"install into {bin_dir(cache_dir)}, or place it on PATH"
    )


def detector_status(cache_dir: str | Path | None = None) -> dict[str, Any]:
    status: dict[str, Any] = {
        "cache_dir": str(default_cache_dir() if cache_dir is None else Path(cache_dir)),
        "bin_dir": str(bin_dir(cache_dir)),
        "executables": {},
        "manifest": None,
    }
    for name in ("wqrs", "eplimited"):
        try:
            path = find_executable(name, cache_dir=cache_dir)
            status["executables"][name] = str(path)
        except DetectorNotFoundError as exc:
            status["executables"][name] = None
            status[f"{name}_error"] = str(exc)
    mp = manifest_path(cache_dir)
    if mp.exists():
        try:
            status["manifest"] = json.loads(mp.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            status["manifest"] = str(mp)
    return status


def _download(url: str, out: Path) -> DetectorSource:
    out.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, out)
    license_note = "GPL-2.0-or-later upstream" if out.name == "wqrs.c" else "LGPL-2.0-or-later upstream"
    return DetectorSource(out.name, url, str(out), _sha256(out), license_note)


def download_sources(cache_dir: str | Path | None = None) -> list[DetectorSource]:
    root = default_cache_dir() if cache_dir is None else Path(cache_dir)
    src = root / "sources"
    sources = [_download(WFDB_WQRS_URL, src / "wfdb" / "app" / "wqrs.c")]
    for name in EPLIMITED_FILES:
        sources.append(_download(f"{ECGKIT_BASE_URL}/{name}", src / "ecgkit" / "eplimited" / name))
    return sources


def copy_detectors_from_dir(source_bin_dir: str | Path, cache_dir: str | Path | None = None) -> dict[str, str | None]:
    src = Path(source_bin_dir)
    if not src.exists() or not src.is_dir():
        raise FileNotFoundError(f"source bin directory does not exist: {src}")
    dst = bin_dir(cache_dir)
    dst.mkdir(parents=True, exist_ok=True)
    copied: dict[str, str | None] = {"wqrs": None, "eplimited": None}
    for name in ("wqrs", "eplimited"):
        for candidate in _candidate_names(name):
            p = src / candidate
            if p.exists() and p.is_file():
                out = dst / p.name
                shutil.copy2(p, out)
                copied[name] = str(out)
                break
    for pattern in ("*.dll", "wfdb-*", "libcurl-*"):
        for dep in src.glob(pattern):
            if dep.is_file():
                shutil.copy2(dep, dst / dep.name)
    return copied


def _run_build_command(cmd: list[str], cwd: Path) -> None:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"build command failed: {' '.join(cmd)}\n{msg[:2000]}")


def compile_sources(
    cache_dir: str | Path | None = None,
    *,
    compiler: Literal["auto", "gcc", "cl"] = "auto",
    wfdb_include: str | Path | None = None,
    wfdb_lib: str | Path | None = None,
) -> list[list[str]]:
    """Compile detector sources when a local WFDB C development environment exists."""

    root = default_cache_dir() if cache_dir is None else Path(cache_dir)
    src_root = root / "sources"
    out_bin = bin_dir(root)
    out_bin.mkdir(parents=True, exist_ok=True)
    commands: list[list[str]] = []

    selected = compiler
    if selected == "auto":
        selected = "cl" if os.name == "nt" and shutil.which("cl") else "gcc"

    if selected == "gcc":
        wqrs_src = src_root / "wfdb" / "app" / "wqrs.c"
        epl_src = src_root / "ecgkit" / "eplimited"
        common_flags = ["gcc", "-O2"]
        if wfdb_include:
            common_flags.extend(["-I", str(wfdb_include)])
        lib_flags = []
        if wfdb_lib:
            lib_flags.extend(["-L", str(wfdb_lib)])
            lib_flags.append(f"-Wl,-rpath,{wfdb_lib}")
        wqrs_cmd = [*common_flags, "-o", str(out_bin / "wqrs"), str(wqrs_src), *lib_flags, "-lwfdb", "-lm"]
        epl_files = [str(epl_src / name) for name in EPLIMITED_FILES if name.endswith(".c")]
        epl_cmd = [
            *common_flags,
            "-I",
            str(epl_src),
            "-o",
            str(out_bin / "eplimited"),
            *epl_files,
            *lib_flags,
            "-lwfdb",
            "-lm",
        ]
        for cmd in (wqrs_cmd, epl_cmd):
            _run_build_command(cmd, root)
            commands.append(cmd)
        return commands

    if selected == "cl":
        if not wfdb_include or not wfdb_lib:
            raise RuntimeError("MSVC build requires --wfdb-include and --wfdb-lib")
        wqrs_src = src_root / "wfdb" / "app" / "wqrs.c"
        epl_src = src_root / "ecgkit" / "eplimited"
        wqrs_cmd = [
            "cl",
            "/O2",
            f"/I{wfdb_include}",
            f"/Fe:{out_bin / _exe_name('wqrs')}",
            str(wqrs_src),
            "/link",
            f"/LIBPATH:{wfdb_lib}",
            "wfdb-10.5.lib",
        ]
        epl_files = [str(epl_src / name) for name in EPLIMITED_FILES if name.endswith(".c")]
        epl_cmd = [
            "cl",
            "/O2",
            f"/I{wfdb_include}",
            f"/I{epl_src}",
            f"/Fe:{out_bin / _exe_name('eplimited')}",
            *epl_files,
            "/link",
            f"/LIBPATH:{wfdb_lib}",
            "wfdb-10.5.lib",
        ]
        for cmd in (wqrs_cmd, epl_cmd):
            _run_build_command(cmd, root)
            commands.append(cmd)
        return commands

    raise ValueError(f"unknown compiler: {compiler}")


def install_detectors(
    *,
    cache_dir: str | Path | None = None,
    from_bin_dir: str | Path | None = None,
    download: bool = True,
    compile: bool = False,
    compiler: Literal["auto", "gcc", "cl"] = "auto",
    wfdb_include: str | Path | None = None,
    wfdb_lib: str | Path | None = None,
) -> InstallManifest:
    root = default_cache_dir() if cache_dir is None else Path(cache_dir)
    root.mkdir(parents=True, exist_ok=True)
    sources: list[DetectorSource] = []
    build_commands: list[list[str]] = []
    copied: dict[str, str | None] = {}
    if from_bin_dir is not None:
        copied = copy_detectors_from_dir(from_bin_dir, root)
    if download:
        sources = download_sources(root)
    if compile:
        if not sources:
            sources = download_sources(root)
        build_commands = compile_sources(
            root,
            compiler=compiler,
            wfdb_include=wfdb_include,
            wfdb_lib=wfdb_lib,
        )

    executables: dict[str, str | None] = {}
    for name in ("wqrs", "eplimited"):
        try:
            executables[name] = str(find_executable(name, cache_dir=root))
        except DetectorNotFoundError:
            executables[name] = copied.get(name)

    manifest = InstallManifest(
        cache_dir=str(root),
        bin_dir=str(bin_dir(root)),
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        platform=sys.platform,
        sources=sources,
        executables=executables,
        build_commands=build_commands,
        license_note=(
            "wfdb-qrs-kit Python code is MIT. wqrs is GPL-2.0-or-later upstream; "
            "EP Limited detector sources are LGPL-2.0-or-later upstream. "
            "This manifest records provenance and does not relicense those components."
        ),
    )
    manifest_path(root).write_text(manifest.to_json(), encoding="utf-8")
    return manifest


def verify_source_checksum(path: str | Path, expected_sha256: str) -> None:
    actual = _sha256(Path(path))
    if actual.lower() != expected_sha256.lower():
        raise SourceVerificationError(
            f"sha256 mismatch for {path}: expected {expected_sha256}, got {actual}"
        )
