"""Shared test set-up: load the shipped data set once per test run.

About 40 test modules load ``data/`` in their own fixtures, and each load
(with the JSON Schema check) takes about two seconds. The data set is
read-only, so ``load_dataset`` on the shipped ``data/`` directory returns the
same object for the whole run. Any other directory (fixtures, temporary
copies) is loaded fresh every time, and so is every other loader function.
"""

from __future__ import annotations

from pathlib import Path

import errata_guard.core as core
import errata_guard.core.loader as loader

SHIPPED_DATA = (Path(__file__).resolve().parents[1] / "data").resolve()

_load_dataset = loader.load_dataset
_shipped: list[loader.ErrataDataset] = []


def _load_dataset_once(data_dir: str | Path | None = None) -> loader.ErrataDataset:
    root = Path(data_dir) if data_dir is not None else loader.default_data_dir()
    if root.resolve() != SHIPPED_DATA:
        return _load_dataset(data_dir)
    if not _shipped:
        _shipped.append(_load_dataset(data_dir))
    return _shipped[0]


loader.load_dataset = _load_dataset_once
core.load_dataset = _load_dataset_once
