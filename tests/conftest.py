import pytest

from copium import filters
from tests.fixtures import fake_english_probability


@pytest.fixture(autouse=True)
def fake_language_model(monkeypatch):
    monkeypatch.setattr(filters, "english_probability", fake_english_probability)
