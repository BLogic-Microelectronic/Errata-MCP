import shutil
from pathlib import Path

import pytest

from mcu_errata_mcp.core import ErrataDataset, load_dataset

FIXTURE_DATA = Path(__file__).resolve().parents[1] / "fixtures" / "data"


@pytest.fixture(scope="session")
def dataset() -> ErrataDataset:
    return load_dataset(FIXTURE_DATA)


@pytest.fixture
def data_copy(tmp_path: Path) -> Path:
    """A writable copy of the fixture data, for tests that break it on purpose."""
    dest = tmp_path / "data"
    shutil.copytree(FIXTURE_DATA, dest)
    return dest
