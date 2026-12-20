<p align="center">
  <img src="./docs/media/r-peaks.webp" width="100%" alt="A conceptual ECG trace on a blue grid shows two sets of detector markers aligned at four synthetic R peaks.">
</p>

# wfdb-qrs-kit

Robust Python wrappers and setup utilities for WFDB-compatible ECG QRS detectors,
with first-class support for the paper-era `wqrs` and EP Limited / Hamilton
detectors used in classic ECG signal-quality experiments.

The package code is MIT licensed. The external detector programs keep their
original upstream licenses; see [NOTICE](NOTICE).

## Install

```bash
pip install wfdb-qrs-kit
```

For local development:

```bash
git clone https://github.com/Sanssssssssssssssss/wfdb-qrs-kit.git
cd wfdb-qrs-kit
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -e ".[dev,docs]"
```

## Detector setup

`wfdb-qrs-kit` does not bundle GPL/LGPL detector binaries in the default wheel.
Point it at existing detector executables, copy executables into the package
cache, or explicitly download/compile upstream sources.

```bash
wfdb-qrs-kit doctor

wfdb-qrs-kit install-detectors \
  --from-bin-dir E:\path\to\wfdb\bin \
  --no-download

wfdb-qrs-kit install-detectors --download --compile --compiler gcc
```

Executable discovery order is:

1. explicit API argument,
2. `WFDB_QRS_KIT_WQRS_EXE` / `WFDB_QRS_KIT_EPLIMITED_EXE`,
3. legacy `SQI_WQRS_EXE` / `SQI_EPLIMITED_EXE`,
4. `wfdb-qrs-kit` user cache,
5. system `PATH`.

## Python quickstart

```python
import numpy as np
from wfdb_qrs_kit import detect_both

fs = 125
t = np.arange(10 * fs) / fs
ecg = 0.1 * np.sin(2 * np.pi * 1.0 * t)
for beat in range(1, 10):
    ecg += np.exp(-0.5 * ((t - beat) / 0.018) ** 2)

results = detect_both(ecg, fs=fs, leads=["II"])
print(results["wqrs"][0].samples)
print(results["eplimited"][0].samples)
```

For 2D inputs, the default shape is `(samples, leads)`:

```python
ecg12 = np.repeat(ecg[:, None], 12, axis=1)
leads = ["I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3", "V4", "V5", "V6"]
results = detect_both(ecg12, fs=125, leads=leads)
```

## CLI quickstart

```bash
wfdb-qrs-kit detect example.npy --fs 125 --leads II
```

The command prints JSON containing per-lead sample indices and metadata.

## Development checks

```bash
python -m pytest -m "not integration and not stress and not alignment"
python -m pytest -m integration
python -m pytest -m stress
python -m build
python -m twine check dist/*
```

Integration and stress tests require real detector executables. Use `doctor` to
confirm that `wqrs` and `eplimited` are discoverable.

The docs include a WSL/Linux no-sudo path for building WFDB C into a local
prefix and compiling the detectors with gcc.

## License boundary

This repository's Python wrapper, tests, examples, and documentation are MIT.
The package can call or help build external detector programs:

- `wqrs`: upstream header states GPL-2.0-or-later.
- EP Limited / Hamilton detector sources: upstream headers state GNU Library
  General Public License version 2 or later.

The default wheel does not vendor those sources or binaries. Any local copy or
compiled executable remains governed by its upstream license.
