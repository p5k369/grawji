"""Tests for the logging setup."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError

import pytest

import grawji
from grawji import logsetup


def test_versions_line_names_grawji_and_rawji(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The line carries both versions."""
    monkeypatch.setattr(logsetup, "version", lambda _name: "1.1.2")
    assert logsetup.versions_line() == (
        f"grawji {grawji.__version__}, rawji 1.1.2"
    )


def test_versions_line_survives_a_rawji_without_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A rawji that was not installed as a package reads as unknown."""

    def missing(name: str) -> str:
        raise PackageNotFoundError(name)

    monkeypatch.setattr(logsetup, "version", missing)
    assert logsetup.versions_line().endswith("rawji unknown")
