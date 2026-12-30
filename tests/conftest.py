"""Keep replay scratch files local and isolated from other Windows accounts."""

from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


@pytest.fixture
def replay_dir() -> Iterator[Path]:
    root = Path(".cache/replay-tests")
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as folder:
        yield Path(folder)
