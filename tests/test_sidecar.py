"""Tests for the per-image sidecar storage."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from grawji.crop import CropRotate
from grawji.marks import Label, Marks
from grawji.pairs import Source
from grawji.recipe import Recipe
from grawji.sidecar import (
    load_crop,
    load_exposure,
    load_marks,
    load_recipe,
    save_crop,
    save_exposure,
    save_marks,
    save_recipe,
    save_source,
    sidecar_path,
    summary,
)


def test_sidecar_round_trip(tmp_path: Path) -> None:
    """Geometry survives a save/load cycle next to the RAF."""
    raf = tmp_path / "DSCF0001.RAF"
    raf.write_bytes(b"raf")
    value = CropRotate(orientation=90, angle=2.5, rect=(0.1, 0.1, 0.7, 0.6))
    save_crop(raf, value)
    assert sidecar_path(raf).name == "DSCF0001.RAF.grawji.json"
    assert load_crop(raf) == value


def test_sidecar_identity_removes_file(tmp_path: Path) -> None:
    """Resetting the geometry deletes the sidecar again."""
    raf = tmp_path / "DSCF0002.RAF"
    raf.write_bytes(b"raf")
    save_crop(raf, CropRotate(orientation=90))
    assert sidecar_path(raf).exists()
    save_crop(raf, CropRotate())
    assert not sidecar_path(raf).exists()


def test_sidecar_exposure(tmp_path: Path) -> None:
    """Per-image EV lives beside the crop; each survives the other."""
    raf = tmp_path / "DSCF0004.RAF"
    raf.write_bytes(b"raf")
    assert load_exposure(raf) is None
    save_exposure(raf, 1 + 2 / 3)
    save_crop(raf, CropRotate(orientation=90))
    assert load_exposure(raf) == pytest.approx(1 + 2 / 3)
    assert load_crop(raf).orientation == 90
    # Resetting the crop keeps the EV, so the file stays.
    save_crop(raf, CropRotate())
    assert sidecar_path(raf).exists()
    assert load_exposure(raf) == pytest.approx(1 + 2 / 3)
    assert load_crop(raf) == CropRotate()
    # Removing the EV as well deletes the whole sidecar.
    save_exposure(raf, None)
    assert not sidecar_path(raf).exists()


def test_sidecar_exposure_sanitized(tmp_path: Path) -> None:
    """Stored EV is clamped to the camera-honored range or ignored."""
    raf = tmp_path / "DSCF0005.RAF"
    raf.write_bytes(b"raf")
    sidecar_path(raf).write_text(
        json.dumps({"version": 1, "exposure": 9.0}), encoding="utf-8"
    )
    assert load_exposure(raf) == 3.0
    sidecar_path(raf).write_text(
        json.dumps({"version": 1, "exposure": "bad"}), encoding="utf-8"
    )
    assert load_exposure(raf) is None


def test_sidecar_preserves_unknown_keys(tmp_path: Path) -> None:
    """Keys from future versions survive this version's writes."""
    raf = tmp_path / "DSCF0006.RAF"
    raf.write_bytes(b"raf")
    sidecar_path(raf).write_text(
        json.dumps({"version": 1, "rating": 5}), encoding="utf-8"
    )
    save_exposure(raf, 0.5)
    save_crop(raf, CropRotate(orientation=180))
    data = json.loads(sidecar_path(raf).read_text(encoding="utf-8"))
    assert data["rating"] == 5
    assert data["exposure"] == 0.5
    assert data["version"] == 1
    # An identity crop and no EV still keep the file: rating remains.
    save_crop(raf, CropRotate())
    save_exposure(raf, None)
    assert sidecar_path(raf).exists()
    data = json.loads(sidecar_path(raf).read_text(encoding="utf-8"))
    assert data == {"version": 1, "rating": 5}


def test_sidecar_missing_or_corrupt(tmp_path: Path) -> None:
    """Absent or unreadable sidecars fall back to the identity."""
    raf = tmp_path / "DSCF0003.RAF"
    assert load_crop(raf) == CropRotate()
    sidecar_path(raf).write_text("not json", encoding="utf-8")
    assert load_crop(raf) == CropRotate()
    sidecar_path(raf).write_text(json.dumps({"crop": 5}), encoding="utf-8")
    assert load_crop(raf) == CropRotate()


def test_sidecar_marks_live_beside_the_edits(tmp_path: Path) -> None:
    """Marks are one more key; clearing them keeps the edits."""
    raf = tmp_path / "DSCF0010.RAF"
    raf.write_bytes(b"raf")
    marks = Marks(rating=3, labels=frozenset({Label.GREEN}), export=True)
    save_marks(raf, marks)
    save_crop(raf, CropRotate(orientation=90))
    assert load_marks(raf) == marks
    stored = json.loads(sidecar_path(raf).read_text(encoding="utf-8"))
    assert stored["marks"] == {
        "rating": 3,
        "labels": ["green"],
        "export": True,
    }
    save_marks(raf, Marks())
    assert load_marks(raf) == Marks()
    assert load_crop(raf).orientation == 90
    save_crop(raf, CropRotate())
    assert not sidecar_path(raf).exists()


def test_sidecar_summary_reads_everything_once(tmp_path: Path) -> None:
    """The browsing views get edits and marks from one read."""
    raf = tmp_path / "DSCF0011.RAF"
    raf.write_bytes(b"raf")
    assert summary(raf).marks.is_empty
    save_exposure(raf, 1.0)
    save_marks(raf, Marks(rating=-1))
    found = summary(raf)
    assert (found.has_crop, found.has_ev) == (False, True)
    assert found.marks.rejected


def test_sidecar_source_lives_beside_the_rest(tmp_path: Path) -> None:
    """The picked source is one more key, None clears it."""
    raf = tmp_path / "DSCF0012.RAF"
    raf.write_bytes(b"raf")
    assert summary(raf).source is None
    save_source(raf, Source.CAMERA)
    assert summary(raf).source is Source.CAMERA
    save_source(raf, None)
    assert not sidecar_path(raf).exists()


def test_sidecar_recipe_round_trip(tmp_path: Path) -> None:
    """Recipe edits live in the sidecar's own key, EV excluded."""
    raf = tmp_path / "DSCF0013.RAF"
    raf.write_bytes(b"raf")
    assert load_recipe(raf) is None
    recipe = Recipe(film_simulation="Acros", shadows=2.0, exposure=1.5)
    save_recipe(raf, recipe)
    stored = load_recipe(raf)
    assert stored is not None
    assert stored.film_simulation == "Acros"
    assert stored.shadows == 2.0
    assert stored.exposure == 0.0
    data = json.loads(sidecar_path(raf).read_text(encoding="utf-8"))
    assert data["recipe"]["exposure"] == 0.0
    save_exposure(raf, 1.5)
    assert load_recipe(raf) == stored
    save_recipe(raf, None)
    assert load_recipe(raf) is None
    assert load_exposure(raf) == 1.5
