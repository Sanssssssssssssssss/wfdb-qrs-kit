from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from ._version import __version__
from .detectors import detect_many
from .install import detector_status, install_detectors


def _load_signal(path: Path) -> np.ndarray:
    if path.suffix.lower() == ".npy":
        return np.load(path)
    delimiter = "," if path.suffix.lower() in {".csv", ".txt"} else None
    return np.loadtxt(path, delimiter=delimiter)


def _results_to_jsonable(results: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for detector, items in results.items():
        out[detector] = [
            {
                "lead_name": r.lead_name,
                "fs": r.fs,
                "count": r.count,
                "samples": r.samples.astype(int).tolist(),
                "metadata": dict(r.metadata),
            }
            for r in items
        ]
    return out


def _cmd_doctor(args: argparse.Namespace) -> int:
    status = detector_status(args.cache_dir)
    status["package_version"] = __version__
    status["python"] = sys.version
    print(json.dumps(status, indent=2))
    return 0


def _cmd_install(args: argparse.Namespace) -> int:
    manifest = install_detectors(
        cache_dir=args.cache_dir,
        from_bin_dir=args.from_bin_dir,
        download=not args.no_download,
        compile=args.compile,
        compiler=args.compiler,
        wfdb_include=args.wfdb_include,
        wfdb_lib=args.wfdb_lib,
    )
    print(manifest.to_json())
    return 0


def _cmd_detect(args: argparse.Namespace) -> int:
    sig = _load_signal(Path(args.input))
    detectors = tuple(args.detectors.split(","))
    leads = args.leads.split(",") if args.leads else None
    results = detect_many(
        sig,
        fs=args.fs,
        detectors=detectors,
        leads=leads,
        axis=args.axis,
        cache_dir=args.cache_dir,
        work_dir=args.work_dir,
        nan_policy=args.nan_policy,
        record_id=args.record_id,
        eplimited_warmup_sec=args.eplimited_warmup_sec,
        timeout_sec=args.timeout_sec,
    )
    print(json.dumps(_results_to_jsonable(results), indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="wfdb-qrs-kit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="Print detector, compiler, cache, and manifest status.")
    doctor.add_argument("--cache-dir", default=None)
    doctor.set_defaults(func=_cmd_doctor)

    install = sub.add_parser("install-detectors", help="Download/copy/compile detector executables.")
    install.add_argument("--cache-dir", default=None)
    install.add_argument("--from-bin-dir", default=None, help="Copy existing detector executables from a directory.")
    install.add_argument("--no-download", action="store_true", help="Do not download upstream source files.")
    install.add_argument("--compile", action="store_true", help="Compile downloaded sources.")
    install.add_argument("--compiler", choices=["auto", "gcc", "cl"], default="auto")
    install.add_argument("--wfdb-include", default=None)
    install.add_argument("--wfdb-lib", default=None)
    install.set_defaults(func=_cmd_install)

    detect = sub.add_parser("detect", help="Run detectors on a .npy or text/CSV signal file.")
    detect.add_argument("input")
    detect.add_argument("--fs", required=True, type=float)
    detect.add_argument("--detectors", default="wqrs,eplimited")
    detect.add_argument("--leads", default=None)
    detect.add_argument("--axis", type=int, default=0)
    detect.add_argument("--cache-dir", default=None)
    detect.add_argument("--work-dir", default=None)
    detect.add_argument("--nan-policy", choices=["raise", "linear_interpolate"], default="raise")
    detect.add_argument("--record-id", default=None)
    detect.add_argument("--eplimited-warmup-sec", type=float, default=8.0)
    detect.add_argument("--timeout-sec", type=float, default=60.0)
    detect.set_defaults(func=_cmd_detect)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
