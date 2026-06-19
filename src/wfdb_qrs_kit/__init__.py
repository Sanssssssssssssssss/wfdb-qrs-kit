from __future__ import annotations

from ._version import __version__
from .detectors import detect_both, detect_eplimited, detect_many, detect_wqrs
from .exceptions import (
    DetectorExecutionError,
    DetectorNotFoundError,
    SignalValidationError,
    SourceVerificationError,
    WFDBQRSKitError,
)
from .types import DetectionResult, DetectorExecutables

__all__ = [
    "DetectionResult",
    "DetectorExecutables",
    "DetectorExecutionError",
    "DetectorNotFoundError",
    "SignalValidationError",
    "SourceVerificationError",
    "WFDBQRSKitError",
    "__version__",
    "detect_both",
    "detect_eplimited",
    "detect_many",
    "detect_wqrs",
]
