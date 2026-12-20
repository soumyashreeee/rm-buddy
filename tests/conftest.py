from pathlib import Path

import pytest

from callprep.fixture_build import write_fixtures
from callprep.generate import generate
from callprep.load import load_sources

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session", autouse=True)
def prepared_book():
    generate(seed=7)
    write_fixtures()
    return load_sources()


@pytest.fixture
def sources(prepared_book):
    return prepared_book
