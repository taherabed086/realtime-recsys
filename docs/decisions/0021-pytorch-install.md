# 0021: Install PyTorch with CUDA 13.0

- Status: accepted
- Date: 2026-12-05

## Problem
The two-tower network (decision 0020) is written in PyTorch and trained on the desktop GPU (RTX 5070).
On Windows, `uv add torch` installs a CPU-only build, because PyPI hosts only CPU builds for Windows.
The RTX 5070 is a Blackwell card (compute capability 12.0, sm_120); only CUDA 12.8 and newer support it.

## Options considered
1. CPU build from PyPI: no extra settings, small download / no GPU, so training is much slower.
2. CUDA 12.8 build (`cu128`): the first CUDA with Blackwell support, older and more tested /
   not sure it is still offered for the newest PyTorch (the uv guide lists cu118, cu126 and cu130).
3. CUDA 13.0 build (`cu130`): the newest, supports Blackwell, works with the installed driver (621.47) /
   needs a recent driver; large download (several GB), also on the laptop.

Options 2 and 3 both need a PyTorch package index in `pyproject.toml`, as the official uv guide shows.

## Decision
Option 3: `torch` 2.14.1 with CUDA 13.0 from `https://download.pytorch.org/whl/cu130`.
The index is marked `explicit = true`, so it is used for `torch` only; every other package still comes from PyPI.
It is used on Windows and Linux (`sys_platform` marker); other systems fall back to PyPI.

## Why
It is the current CUDA build in the uv guide, it supports the card, and it was tested before this decision:
`torch.cuda.is_available()` is True, the card is seen as compute capability (12, 0),
a 4096 x 4096 matrix product runs on the GPU, and all 45 tests pass.

## Consequences
- `uv sync` on the laptop also downloads the CUDA build; it runs there on the CPU, and we train only on the desktop.
- The desktop needs an NVIDIA driver that supports CUDA 13 (the installed 621.47 does).
- Windows Smart App Control blocked unsigned DLLs (for example from `implicit`) and the `pytest.exe` launcher.
  The student turned it off on the desktop; with it on, `test_als.py` cannot run.
- If PyTorch is updated later, check that the new build still supports sm_120.
