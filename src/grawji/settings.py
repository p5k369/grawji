"""Persistent application settings."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from grawji import safefile

FROM_IMAGE = "__from_image__"
FROM_IMAGE_LABEL = "From image"


def config_dir() -> Path:
    """Return grawji's config directory (honors XDG_CONFIG_HOME)."""
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "grawji"


def settings_path() -> Path:
    """Return the path to the settings JSON file."""
    return config_dir() / "settings.json"


def cache_dir() -> Path:
    """Return grawji's cache directory (honors XDG_CACHE_HOME)."""
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "grawji"


@dataclass
class Settings:
    """User-configurable application settings.

    Attributes:
        open_recipe: The sticky recipe selection applied to each opened
            image. FROM_IMAGE loads each image's own in-camera recipe.
            Any other value is a saved recipe name applied to every image.
        carry_edits: Whether unsaved recipe edits follow to the next
            opened image. When False, every image starts from its own
            in-camera recipe (or the sticky selection); the per-image
            exposure always resets either way.
        sidebar_width: Width of the left side panel in pixels; drag the
            pane handle to 0 to collapse it (remembered across runs).
        canvas_background: Preview background CSS class ("" = themed).
        last_folder: Last folder opened in the filmstrip (re-scanned on
            startup); empty means none.
        window_width: Last window width in pixels (0 = use the default).
        window_height: Last window height in pixels (0 = use the default).
        jpeg_quality: JPEG quality for exports, 1 to 100.
        batch_overwrite: On batch export, re-export images whose JPEG
            already exists in the target folder. When False, such images
            are skipped so an interrupted batch can be resumed cheaply.
        batch_clear_marks: After Export Marked, clear the export mark
            of every image that ended up in the folder.
        wb_grid_tint: When True, tint each white-balance shift grid cell
            with the color it nudges the image toward.
        grid_tile_px: Height of one tile in the folder grid.
        nav_glide_speed: Filmstrip scroll speed while an arrow is held,
            in pixels per second.
        pair_source: What a RAW+JPEG shot opens with until it is switched.
        drag_action: What an unmodified drag of images onto a folder
            does, "move" or "copy". Holding Ctrl when starting a drag
            always copies, Shift always moves.
        camera_auto_reconnect: Reopen the current image automatically
            when a camera appears on USB.
        bookmarks: Bookmarked folder paths, shown at the top of the
            folder tree in the order they were added.
        color_scheme: UI theme: "default" follows the desktop, "light" or
            "dark" forces that scheme.
        show_histogram: Whether the histogram overlay is shown on the
            preview.
        show_marks_bar: Whether the marks bar floats over the preview.
        last_export_dir: Folder of the most recent export.
        the export dialogs open here. Empty means none.
        last_backup_dir: Folder of the most recent camera-settings
            backup or restore.
        last_fileop_dir: Destination folder of the most recent copy or
            move. Those dialogs open here. Empty means none.
        expanded_folders: Folder-tree paths that were expanded, restored on
            startup so the tree reopens as it was left.
        last_image: Path of the image selected in the filmstrip, reselected
            on startup when it is still present. Empty means none.
        crop_guides: Composition guides shown in the crop editor
            ("None", "Thirds", "Grid", ...).
        export_border_enabled: Whether exports get a framing border.
        export_border_percent: Width of the border as a percentage of
            the image's longer edge (the minimum frame on every side).
        export_border_color: The border color as an RRGGBB hex string.
        export_border_aspect: Pad the framed canvas to this "W:H"
            aspect ratio with the border color.
        export_max_edge: Downscale exports so the longer edge is at
            most this many pixels. 0 keeps the original size. Never
            upscales.
        export_artist: EXIF Artist written into exports. Empty writes nothing.
        export_copyright: EXIF Copyright written into exports. Empty
            writes nothing.
        export_write_marks: Stamp the image's rating and first color
            label into exports, as EXIF and XMP rating and XMP label.
        export_provenance: Record the applied recipe's name in the
            exported JPEG's EXIF user comment.
        export_format: Output format for exports, one of
            imaging.export.FORMATS.
        edit_match_budget: Renders a recipe-from-edit search may make
            before it settles for the best it has.
        carriers: Per body model, the lensless uncompressed RAFs the
            body develops foreign RAFs through.
        crossbody_micro_contrast: Restore the micro contrast the
            resampling of a cross-body export takes away.
    """

    open_recipe: str = FROM_IMAGE
    carry_edits: bool = True
    sidebar_width: int = 240
    canvas_background: str = ""
    last_folder: str = ""
    window_width: int = 0
    window_height: int = 0
    jpeg_quality: int = 95
    batch_overwrite: bool = False
    batch_clear_marks: bool = True
    wb_grid_tint: bool = True
    nav_glide_speed: int = 600
    grid_tile_px: int = 240
    drag_action: str = "move"
    pair_source: str = "raw"
    camera_auto_reconnect: bool = True
    bookmarks: list[str] = field(default_factory=list)
    color_scheme: str = "default"
    show_histogram: bool = False
    show_marks_bar: bool = True
    last_export_dir: str = ""
    last_fileop_dir: str = ""
    last_backup_dir: str = ""
    expanded_folders: list[str] = field(default_factory=list)
    last_image: str = ""
    crop_guides: str = "Thirds"
    export_border_enabled: bool = False
    export_border_percent: float = 3.0
    export_border_color: str = "#ffffff"
    export_border_aspect: str = "None"
    export_max_edge: int = 0
    export_artist: str = ""
    export_copyright: str = ""
    carriers: dict[str, dict[str, str]] = field(default_factory=dict)
    crossbody_micro_contrast: bool = True
    export_provenance: bool = True
    export_write_marks: bool = True
    edit_match_budget: int = 900
    export_format: str = "jpeg"

    def to_dict(self) -> dict[str, object]:
        """Return a plain dict for JSON storage."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> Settings:
        """Build settings from a stored dict, ignoring unknown keys."""
        known = {f: data[f] for f in cls.__dataclass_fields__ if f in data}
        if "export_format" not in known and data.get("export_jxl"):
            known["export_format"] = "jxl"
        carriers = known.get("carriers")
        if isinstance(carriers, dict):
            known["carriers"] = {
                model: {"": paths} if isinstance(paths, str) else paths
                for model, paths in carriers.items()
            }
        return cls(**known)  # type: ignore[arg-type]


def load_settings(path: Path) -> Settings:
    """Load settings from path, returning defaults if unreadable."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Settings()
    if not isinstance(data, dict):
        return Settings()
    return Settings.from_dict(data)


def save_settings(settings: Settings, path: Path) -> None:
    """Write settings to path as JSON, creating parent dirs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    safefile.write_text(path, json.dumps(settings.to_dict(), indent=2))
