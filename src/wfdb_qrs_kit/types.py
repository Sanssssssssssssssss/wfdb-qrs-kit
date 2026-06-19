from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np


@dataclass(frozen=True)
class DetectionResult:
    """Detected QRS sample indices for one detector on one lead."""

    samples: np.ndarray
    detector: str
    fs: float
    lead_name: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.samples)

    @property
    def times_sec(self) -> np.ndarray:
        return self.samples.astype(np.float64) / float(self.fs)


@dataclass(frozen=True)
class DetectorExecutables:
    """Resolved detector executable paths."""

    wqrs: Path | None = None
    eplimited: Path | None = None
