from __future__ import annotations


class WFDBQRSKitError(RuntimeError):
    """Base exception for wfdb-qrs-kit failures."""


class SignalValidationError(ValueError, WFDBQRSKitError):
    """Raised when an input signal cannot be normalized safely."""


class DetectorNotFoundError(FileNotFoundError, WFDBQRSKitError):
    """Raised when a detector executable cannot be found."""


class DetectorExecutionError(WFDBQRSKitError):
    """Raised when a detector process exits unsuccessfully."""


class SourceVerificationError(WFDBQRSKitError):
    """Raised when downloaded detector sources fail integrity checks."""
