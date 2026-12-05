"""Per-image sidecar storage.

One sidecar per RAF holds everything grawji knows about that image:
the recipe edits, the crop/rotate geometry, the per-image EV and the
marks.
The format contract: a top-level "version" plus one key per purpose.
Readers ignore unknown keys, writers preserve them, and "version"
only ever bumps on a break that ignoring keys cannot absorb.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, replace
from pathlib import Path

from grawji.crop import CropRotate
from grawji.marks import Marks
from grawji.pairs import Source, source_of
from grawji.recipe import Recipe

SIDECAR_SUFFIX = ".grawji.json"

# The camera-honored EV range (below -2 the engine falls back to 0).
_EV_MIN = -2.0
_EV_MAX = 3.0

_log = logging.getLogger("grawji")


def sidecar_path(raf_path: Path | str) -> Path:
    """The sidecar path for a RAF: the RAF name plus .grawji.json."""
    raf = Path(raf_path)
    return raf.with_name(raf.name + SIDECAR_SUFFIX)


def _read(raf_path: Path | str) -> dict[str, object]:
    """The sidecar's stored dict, or an empty one when absent/broken."""
    try:
        data = json.loads(sidecar_path(raf_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _update(raf_path: Path | str, key: str, value: object | None) -> None:
    """Read-modify-write one sidecar key."""
    path = sidecar_path(raf_path)
    data = _read(raf_path)
    data.pop("version", None)
    if value is None:
        data.pop(key, None)
    else:
        data[key] = value
    try:
        if data:
            path.write_text(
                json.dumps({"version": 1, **data}, indent=2),
                encoding="utf-8",
            )
        else:
            path.unlink(missing_ok=True)
    except OSError as exc:
        _log.warning("could not write sidecar %s: %s", path, exc)


def load_crop(raf_path: Path | str) -> CropRotate:
    """The RAF's stored geometry, or the identity when absent."""
    value = _read(raf_path).get("crop")
    if not isinstance(value, dict):
        return CropRotate()
    return CropRotate.from_dict(value)


def save_crop(raf_path: Path | str, crop: CropRotate) -> None:
    """Store the RAF's geometry, dropping the key for the identity."""
    _update(raf_path, "crop", None if crop.is_identity else crop.to_dict())


@dataclass(frozen=True, slots=True)
class Summary:
    """What a browsing view needs to know from one sidecar."""

    has_crop: bool = False
    has_ev: bool = False
    marks: Marks = field(default_factory=Marks)
    source: Source | None = None


def summary(raf_path: Path | str) -> Summary:
    """The edit flags and marks, from a single read of the sidecar.

    The two edits are independent: identity crops and cleared EVs are
    stored as absent keys, so key presence means a real edit.
    """
    data = _read(raf_path)
    return Summary(
        has_crop="crop" in data,
        has_ev="exposure" in data,
        marks=Marks.from_dict(data.get("marks")),
        source=source_of(data.get("source")),
    )


def load_recipe(raf_path: Path | str) -> Recipe | None:
    """The RAF's stored recipe edits, or None when never edited.

    The stored recipe carries no exposure: the per-image EV lives in
    its own "exposure" key, so the recipe's exposure is always zeroed
    on save and ignored on load.
    """
    value = _read(raf_path).get("recipe")
    if not isinstance(value, dict):
        return None
    return replace(Recipe.from_dict(value), exposure=0.0)


def save_recipe(raf_path: Path | str, recipe: Recipe | None) -> None:
    """Store the RAF's recipe edits (None removes the key).

    The exposure is dropped: it is persisted separately under the
    "exposure" key, and the recipe key is only about the look.
    """
    _update(
        raf_path,
        "recipe",
        None if recipe is None else replace(recipe, exposure=0.0).to_dict(),
    )


def load_exposure(raf_path: Path | str) -> float | None:
    """The RAF's stored per-image EV, or None when never set."""
    value = _read(raf_path).get("exposure")
    if not isinstance(value, (int, float)):
        return None
    return max(_EV_MIN, min(_EV_MAX, float(value)))


def save_exposure(raf_path: Path | str, exposure: float | None) -> None:
    """Store the RAF's per-image EV (None removes it)."""
    _update(raf_path, "exposure", exposure)


def load_marks(raf_path: Path | str) -> Marks:
    """The RAF's stored marks, or no marks when never set."""
    return Marks.from_dict(_read(raf_path).get("marks"))


def save_marks(raf_path: Path | str, marks: Marks) -> None:
    """Store the RAF's marks, dropping the key when nothing is marked."""
    _update(raf_path, "marks", None if marks.is_empty else marks.to_dict())


def save_source(raf_path: Path | str, source: Source | None) -> None:
    """Store the source picked for a RAW+JPEG shot."""
    _update(raf_path, "source", None if source is None else source.value)
