"""Shared test setup."""

import pytest

from app.llm import tracing


@pytest.fixture(autouse=True)
def _no_tracing(monkeypatch):
    """Tests never send traces, even if Langfuse keys are in .env."""
    monkeypatch.setattr(tracing, "enabled", lambda: False)
