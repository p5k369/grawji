"""Thin adapter around the rawji library.

Implements the "load once, render many" workflow and grawji's own
read-modify-write (RMW) profile strategy:

    open RAF (once, slow):  connect -> send_raf -> get_profile
    change recipe (often):  apply_recipe(base, recipe) -> set_profile
                            -> trigger_conversion -> wait_for_result
    quit:                   disconnect

"""

from __future__ import annotations

import contextlib
import struct
import threading
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, Protocol, cast

import rawji
import usb.core
from rawji.fuji_enums import (
    FUJIFILM_USB_VENDOR_ID,
    ChromeEffect,
    ColorChromeBlue,
    ColorSpace,
    GrainEffect,
    GrainEffectSize,
    ev_to_int,
    grain_effect_code,
    int_to_ev,
    validate_color_temp,
    validate_wb_shift,
)
from rawji.fuji_profile import (
    INDEX_TO_PARAM,
    PROFILE_PARAMS_OFFSET,
    TONE_PARAMS,
    decode_noise_reduction,
    decode_tone_value,
    encode_noise_reduction,
    encode_tone_value,
)

from grawji import raf
from grawji.camera import camera_backup, camera_info
from grawji.camera.camera_info import CameraInUseError
from grawji.recipe import Recipe

# rawji parameter name -> byte offset in the native profile, derived from
# rawji's layout (PROFILE_PARAMS_OFFSET + index * 4).
_index_items = (
    INDEX_TO_PARAM.items()
    if isinstance(INDEX_TO_PARAM, dict)
    else enumerate(INDEX_TO_PARAM)
)
_PARAM_OFFSETS = {
    name: PROFILE_PARAMS_OFFSET + index * 4 for index, name in _index_items
}

# The film-simulation byte sits at its own parameter offset in rawji's layout.
OFFSET_FILM_SIM = _PARAM_OFFSETS["FilmSimulation"]

# The engine renders any out-of-range code as Provia.
FILM_SIM_CODES: dict[str, int] = {e.name: int(e) for e in rawji.FilmSimulation}
_FILM_SIM_NAMES = {v: k for k, v in FILM_SIM_CODES.items()}

# The engine takes the dynamic range as a raw percentage.
_DR_PERCENTAGES: dict[str, int] = {e.name: int(e) for e in rawji.DynamicRange}
_DR_NAMES = {v: k for k, v in _DR_PERCENTAGES.items()}

# Conversion output formats, as the d185 FileType slot encodes them.
FILE_TYPE_CODES = {"tiff8": 9, "tiff16": 11, "heif": 18}


def shot_dynamic_range(base: bytes) -> str | None:
    """The dynamic range the RAF was captured at."""
    offset = _PARAM_OFFSETS["DynamicRange"]
    if offset + 4 > len(base):
        return None
    value = int(struct.unpack("<i", base[offset : offset + 4])[0])
    return _DR_NAMES.get(value)


def clamp_dynamic_range(base: bytes, requested: str) -> str:
    """Lower a requested DR to the shot's ceiling."""
    if requested == "Auto":
        return requested
    ceiling = shot_dynamic_range(base)
    if ceiling is None:
        return requested
    want = _DR_PERCENTAGES.get(requested)
    if want is None or want <= _DR_PERCENTAGES[ceiling]:
        return requested
    return ceiling


# Params that use the value*10 tone encoding.
_TONE_PARAMS = frozenset(TONE_PARAMS)

# Parameters that only exist on bodies with a long-enough profile (the
# high-index effect slots). On shorter profiles (X100F 601 B, X-T3 605 B)
# their offset overruns the profile, so they are skipped rather than fatal.
_OPTIONAL_PARAMS = frozenset(
    {
        "Clarity",
        "ColorChromeBlue",
        "SmoothSkinEffect",
        "BlackImageTone",
        "MonochromaticColorRG",
    }
)

_CLARITY_LIMIT = 5

# Monochromatic Color axes apply only to these black-and-white sims.
_MONO_SIM_PREFIXES = ("Acros", "Monochrome")
_MONO_LIMIT = 18

# Default wait_for_result timeout, in seconds.
DEFAULT_TIMEOUT = 30

# How long a USB device reset needs before the camera answers again.
_USB_RESET_SETTLE_S = 2.0

# How long the desktop may take to let go of the camera after an eject.
_RELEASE_SETTLE_S = 2.0
_RELEASE_POLL_S = 0.05


def _reset_camera_usb() -> None:
    """Reset the camera's USB device to recover a wedged interface."""
    with contextlib.suppress(Exception):
        device = usb.core.find(idVendor=FUJIFILM_USB_VENDOR_ID)
        if device is not None:
            device.reset()
            time.sleep(_USB_RESET_SETTLE_S)


class CameraError(RuntimeError):
    """A camera / PTP operation failed."""


class ForeignRafError(CameraError):
    """The RAF was shot by a different body (PTP error 0x2002).

    Fuji cameras only convert their own RAFs; sending a foreign file
    makes get_profile fail with 0x2002.
    """


class SessionStateError(CameraError):
    """A render was requested before a RAF was opened."""


def _enum_value(enum_cls: Any, name: str, kind: str) -> int:
    """Return the integer profile value for an enum member name.

    Uses exact member lookup (enum_cls[name]) rather than rawji's
    from_name, which mangles camelCase names like "AsShot".

    Args:
        enum_cls: A rawji IntEnum (FilmSimulation / WhiteBalance / ...).
        name: The exact enum member name.
        kind: Human-readable kind, for error messages.

    Raises:
        ValueError: If name is not a member of enum_cls.
    """
    try:
        return int(enum_cls[name])
    except KeyError as e:
        msg = f"unknown {kind}: {name}"
        raise ValueError(msg) from e


def film_simulation_byte(name: str) -> int:
    """Return the profile byte for a film-simulation name.

    Args:
        name: Film-simulation name, e.g. "Velvia" or "RealaAce".

    Returns:
        The byte value written at OFFSET_FILM_SIM.

    Raises:
        ValueError: If the name is not a known film simulation.
    """
    try:
        return FILM_SIM_CODES[name]
    except KeyError as e:
        msg = f"unknown film simulation: {name}"
        raise ValueError(msg) from e


def _clamp_clarity(value: int) -> int:
    """Clamp clarity into the honored -5..+5 range."""
    return max(-_CLARITY_LIMIT, min(_CLARITY_LIMIT, value))


def _grain_code(effect: str, size: str) -> int:
    """Combine grain effect and size into the single @545 profile code."""
    try:
        return int(
            grain_effect_code(GrainEffect[effect], GrainEffectSize[size])
        )
    except KeyError as e:
        msg = f"unknown grain effect/size: {effect}/{size}"
        raise ValueError(msg) from e


def _grain_effect_name(code: int, fallback: str) -> str:
    """Decode the grain effect from the combined @545 code (_grain_code)."""
    return {2: "Weak", 3: "Strong", 4: "Weak", 5: "Strong"}.get(
        code, "Off" if code == int(GrainEffect.Off) else fallback
    )


def _grain_size_name(code: int, fallback: str) -> str:
    """Decode the grain size from the combined @545 code (see _grain_code)."""
    if code in (4, 5):
        return "Large"
    if code in (int(GrainEffect.Off), 2, 3):
        return "Small"
    return fallback


def recipe_changes(recipe: Recipe) -> dict[str, float]:
    """Map a recipe to rawji profile parameter values.

    Args:
        recipe: The recipe to translate.

    Returns:
        A dict of rawji parameter name -> value. Tone values are the raw
        user values here (possibly half steps); encoding to the integer
        profile representation happens in apply_recipe().

    Raises:
        ValueError: If a name is unknown or a tone value is out of range.
    """
    film_sim = film_simulation_byte(recipe.film_simulation)
    rawji.validate_params(
        highlights=recipe.highlights,
        shadows=recipe.shadows,
        color=recipe.color,
        sharpness=recipe.sharpness,
    )
    changes = {
        "FilmSimulation": film_sim,
        "ExposureBias": ev_to_int(recipe.exposure),
        # Grain effect and size share one slot (@545); see _grain_code.
        "GrainEffect": _grain_code(recipe.grain, recipe.grain_size),
        "ColorChromeEffect": _enum_value(
            ChromeEffect, recipe.color_chrome, "color chrome"
        ),
        "SmoothSkinEffect": _enum_value(
            ChromeEffect, recipe.smooth_skin, "smooth skin"
        ),
        "ColorChromeBlue": _enum_value(
            ColorChromeBlue, recipe.color_chrome_blue, "color chrome blue"
        ),
        "Clarity": _clamp_clarity(recipe.clarity),
    }
    if recipe.dynamic_range != "Auto":
        try:
            changes["DynamicRange"] = _DR_PERCENTAGES[recipe.dynamic_range]
        except KeyError as e:
            msg = f"unknown dynamic range: {recipe.dynamic_range}"
            raise ValueError(msg) from e
    changes.update(
        {
            "HighlightTone": recipe.highlights,
            "ShadowTone": recipe.shadows,
            "Color": recipe.color,
            "Sharpness": recipe.sharpness,
            "NoiseReduction": encode_noise_reduction(recipe.noise_reduction),
            "ColorSpace": _enum_value(
                ColorSpace, recipe.color_space, "color space"
            ),
            "WBShiftR": validate_wb_shift(recipe.wb_shift_r),
            "WBShiftB": validate_wb_shift(recipe.wb_shift_b),
        }
    )
    # "AsShot" leaves the RAF's own white balance untouched.
    if recipe.white_balance != "AsShot":
        changes["WBShootCond"] = 2
        changes["WhiteBalance"] = _enum_value(
            rawji.WhiteBalance, recipe.white_balance, "white balance"
        )
        # Color temperature only takes effect in Temperature mode.
        if recipe.white_balance == "Temperature":
            changes["WBColorTemp"] = validate_color_temp(recipe.color_temp)
    # Monochromatic Color toning: only for B&W sims.
    if recipe.film_simulation.startswith(_MONO_SIM_PREFIXES):
        lim = _MONO_LIMIT
        changes["BlackImageTone"] = max(-lim, min(lim, recipe.mono_warm_cool))
        changes["MonochromaticColorRG"] = max(
            -lim, min(lim, recipe.mono_magenta_green)
        )
    return changes


def apply_recipe(base: bytes, recipe: Recipe) -> bytes:
    """Apply a recipe to a native camera profile.

    Patches only the recipe's parameters in place using rawji's profile
    layout, leaving the RAF's own values for everything else intact.

    Args:
        base: Profile bytes read from the camera.
        recipe: The recipe to apply.

    Returns:
        A new profile with the recipe's parameters patched in.

    Raises:
        ValueError: If a name is unknown, a value is out of range, or the
            profile is too short to hold a parameter's offset.
    """
    out = bytearray(base)
    changes = recipe_changes(recipe)
    if "DynamicRange" in changes:
        # Never ask for more DR than the RAF was shot at: the engine
        # renders a too-high request as green garbage.
        effective = clamp_dynamic_range(base, recipe.dynamic_range)
        if effective == "Auto":
            del changes["DynamicRange"]
        else:
            changes["DynamicRange"] = _DR_PERCENTAGES[effective]
    for name, value in changes.items():
        offset = _PARAM_OFFSETS[name]
        if offset + 4 > len(out):
            if name in _OPTIONAL_PARAMS:
                continue
            msg = f"profile too short ({len(base)} bytes) for {name}"
            raise ValueError(msg)
        # Tone values may be half steps (0.5 -> raw 5), so round after
        # the *10 encoding rather than truncating.
        encoded = (
            round(encode_tone_value(value))
            if name in _TONE_PARAMS
            else int(value)
        )
        if encoded < 0:
            encoded = (1 << 32) + encoded
        struct.pack_into("<I", out, offset, encoded)
    return bytes(out)


def apply_file_type(profile: bytes, file_type: str) -> bytes:
    """Patch the output format into a profile."""
    code = FILE_TYPE_CODES.get(file_type)
    offset = _PARAM_OFFSETS["FileType"]
    if code is None or offset + 4 > len(profile):
        return profile
    out = bytearray(profile)
    struct.pack_into("<I", out, offset, code)
    return bytes(out)


def _enum_name(enum_cls: Any, value: int, fallback: str) -> str:
    """Return the member name for an enum value, or fallback."""
    try:
        return str(enum_cls(value).name)
    except ValueError:
        return fallback


def _decode_half_tone(raw: int) -> float:
    """Decode a *10 tone raw value keeping 0.5 steps.

    rawji's decode_tone_value floor-divides and destroys halves
    (raw 5 -> 0 instead of 0.5); this snaps to the nearest half.
    """
    return round(raw / 5) / 2


def recipe_from_profile(base: bytes) -> Recipe:
    """Decode a recipe from a native camera profile (inverse of apply).

    Reads the recipe parameters back out of the profile the camera
    reported, so the UI can start from the image's own in-camera settings.
    Values that don't fit (unknown enum value, too-short profile) fall
    back to the Recipe defaults.

    Args:
        base: Profile bytes read from the camera.

    Returns:
        The recipe encoded in the profile.
    """
    defaults = Recipe()

    def signed(name: str, fallback: int = 0) -> int:
        offset = _PARAM_OFFSETS[name]
        if offset + 4 > len(base):
            return fallback
        return int(struct.unpack("<i", base[offset : offset + 4])[0])

    color_temp = signed("WBColorTemp", defaults.color_temp)
    return Recipe(
        film_simulation=_FILM_SIM_NAMES.get(
            signed("FilmSimulation", 1), defaults.film_simulation
        ),
        white_balance=_enum_name(
            rawji.WhiteBalance, signed("WhiteBalance"), defaults.white_balance
        ),
        dynamic_range=_DR_NAMES.get(
            signed("DynamicRange", 100), defaults.dynamic_range
        ),
        grain=_grain_effect_name(signed("GrainEffect", 1), defaults.grain),
        grain_size=_grain_size_name(
            signed("GrainEffect", 1), defaults.grain_size
        ),
        color_chrome=_enum_name(
            ChromeEffect,
            signed("ColorChromeEffect", 1),
            defaults.color_chrome,
        ),
        color_chrome_blue=_enum_name(
            ColorChromeBlue,
            signed("ColorChromeBlue", 1),
            defaults.color_chrome_blue,
        ),
        clarity=decode_tone_value(signed("Clarity")),
        smooth_skin=_enum_name(
            ChromeEffect, signed("SmoothSkinEffect", 1), defaults.smooth_skin
        ),
        exposure=int_to_ev(signed("ExposureBias")),
        highlights=_decode_half_tone(signed("HighlightTone")),
        shadows=_decode_half_tone(signed("ShadowTone")),
        color=decode_tone_value(signed("Color")),
        sharpness=decode_tone_value(signed("Sharpness")),
        noise_reduction=decode_noise_reduction(
            signed("NoiseReduction", 0x2000)
        ),
        wb_shift_r=signed("WBShiftR"),
        wb_shift_b=signed("WBShiftB"),
        color_temp=color_temp if color_temp > 0 else defaults.color_temp,
        color_space=_enum_name(
            ColorSpace, signed("ColorSpace", 1), defaults.color_space
        ),
    )


class ForeignRaf(Protocol):
    """A stand-in file that develops a foreign RAF on the connected body."""

    @property
    def raf_path(self) -> Path:
        """The stand-in file to upload."""
        ...

    @property
    def ev_offset(self) -> float:
        """EV to add to every recipe."""
        ...

    def finish(self, jpeg: bytes, *, full_resolution: bool) -> bytes:
        """The render as the foreign picture."""
        ...

    def cleanup(self) -> None:
        """Remove the stand-in file."""
        ...


def _same_model(named: str, connected: str) -> bool:
    """Whether a RAF header's model names the connected body."""

    def key(model: str) -> str:
        return "".join(
            ch for ch in model.upper().replace("FUJIFILM", "") if ch.isalnum()
        )

    return key(named) == key(connected)


class CameraSession:
    """A "load once, render many" session around rawji.FujiCamera."""

    def __init__(
        self,
        *,
        camera_factory: Callable[[], Any] | None = None,
        timeout: int = DEFAULT_TIMEOUT,
        usb_reset: Callable[[], None] | None = None,
        open_foreign: Callable[[Path, str], ForeignRaf | None] | None = None,
        claimed: Callable[[], bool] | None = None,
        release_mount: Callable[[], bool] | None = None,
    ) -> None:
        """Create a session.

        Args:
            camera_factory: Callable returning a fresh camera object.
                Defaults to rawji.FujiCamera. Injectable for tests.
            timeout: wait_for_result timeout in seconds.
            usb_reset: Recovery hook run when a connect fails, before the
                one retry. Defaults to a USB device reset, injectable so
                tests never reset real hardware.
            open_foreign: Called with a RAF whose header names another
                body than the connected one.
            claimed: Tells whether another program holds the camera.
            release_mount: Ejects the camera from the desktop when that
                is safe and tells whether it did.
        """
        self._camera_factory: Callable[[], Any] = (
            camera_factory or rawji.FujiCamera
        )
        self._usb_reset = (
            usb_reset if usb_reset is not None else _reset_camera_usb
        )
        self._claimed = (
            claimed if claimed is not None else camera_info.is_camera_claimed
        )
        self._release_mount = release_mount
        self._timeout = timeout
        self._lock = threading.Lock()
        self._open_foreign = open_foreign
        self._camera: Any | None = None
        self._base_profile: bytes | None = None
        self._raf_path: Path | None = None
        self._model: str | None = None
        self._foreign: ForeignRaf | None = None

    @property
    def is_open(self) -> bool:
        """Whether a RAF is currently open."""
        return self._camera is not None

    @property
    def model(self) -> str | None:
        """The connected body's model from its own DeviceInfo."""
        return self._model

    @property
    def raf_path(self) -> Path | None:
        """Path of the currently open RAF, if any."""
        return self._raf_path

    @property
    def foreign(self) -> ForeignRaf | None:
        """The stand-in a foreign RAF is developed through."""
        return self._foreign

    @property
    def profile(self) -> bytes | None:
        """The native profile read from the camera on open, if any."""
        return self._base_profile

    def open(self, raf_path: str | Path, *, may_release: bool = True) -> None:
        """Connect and load a RAF.

        Args:
            raf_path: Path to the RAF file. Must be from the connected body.
            may_release: Whether a desktop mount that blocks the camera
                may be ejected.

        Raises:
            CameraError: If the camera cannot be connected.
            CameraInUseError: If another program holds the camera.
            ForeignRafError: If the RAF was shot by a different body.
        """
        with self._lock:
            self._close_locked()
            try:
                camera, base, foreign = self._open_attempt(raf_path)
            except ForeignRafError:
                raise
            except Exception:
                # Opening is safe to retry - no conversion is in flight yet.
                self._recover(may_release=may_release)
                camera, base, foreign = self._open_attempt(raf_path)
            self._camera = camera
            self._base_profile = base
            self._raf_path = Path(raf_path)
            self._foreign = foreign

    def _recover(self, *, may_release: bool) -> None:
        """Clear the way for the one retry after a failed connect.

        Args:
            may_release: Whether a desktop mount may be ejected.

        Raises:
            CameraInUseError: If another program keeps the camera.
        """
        if not self._claimed():
            self._usb_reset()
            return
        if (
            may_release
            and self._release_mount is not None
            and self._release_mount()
            and self._wait_unclaimed()
        ):
            return
        raise CameraInUseError("the camera is in use by another program")

    def _wait_unclaimed(self) -> bool:
        """Wait for the desktop to let go of the camera after an eject."""
        deadline = time.monotonic() + _RELEASE_SETTLE_S
        while self._claimed():
            if time.monotonic() >= deadline:
                return False
            time.sleep(_RELEASE_POLL_S)
        return True

    def _open_attempt(
        self, raf_path: str | Path
    ) -> tuple[Any, bytes, ForeignRaf | None]:
        """Run one connect."""
        camera = self._camera_factory()
        foreign: ForeignRaf | None = None
        try:
            if not camera.connect():
                raise CameraError("could not connect to camera")
            self._model = self._read_model(camera) or self._model
            foreign = self._prepare_foreign(Path(raf_path))
            upload = foreign.raf_path if foreign is not None else raf_path
            camera.send_raf(str(upload))
            base: bytes = camera.get_profile()
        except Exception as e:
            self._safe_disconnect(camera)
            if foreign is not None:
                foreign.cleanup()
            if camera_info.is_foreign_raf(e):
                raise ForeignRafError(
                    "RAF was shot by a different camera body (PTP 0x2002)"
                ) from e
            raise
        return camera, base, foreign

    def _prepare_foreign(self, raf_path: Path) -> ForeignRaf | None:
        """The stand-in for a RAF of another body."""
        if self._open_foreign is None or self._model is None:
            return None
        named = raf.header_model(raf_path)
        if named is None or _same_model(named, self._model):
            return None
        try:
            prepared = self._open_foreign(raf_path, self._model)
        except Exception as e:
            raise ForeignRafError(
                f"RAF was shot by a {named} and cannot be developed on "
                f"the connected {self._model}: {e}"
            ) from e
        if prepared is None:
            raise ForeignRafError(
                f"RAF was shot by a {named}. The connected {self._model} "
                "has no carrier to develop it through"
            )
        return prepared

    @staticmethod
    def _read_model(camera: Any) -> str | None:
        """The body's self-reported model, or None if unreadable."""
        try:
            _code, _params, data = camera.send_command(0x1001)
            return camera_backup.parse_device_info(data).model
        except Exception:
            return None

    def render(
        self,
        recipe: Recipe,
        *,
        full_resolution: bool,
        file_type: str = "jpeg",
    ) -> bytes:
        """Apply a recipe and render the open RAF.

        Args:
            recipe: The recipe to apply.
            full_resolution: False for a fast preview.
            file_type: Output format, "jpeg" or a key of FILE_TYPE_CODES.

        Returns:
            The rendered image bytes, JPEG unless another file type was
            asked for and the body supports it.

        Raises:
            SessionStateError: If no RAF is open.
        """
        with self._lock:
            if self._camera is None or self._base_profile is None:
                raise SessionStateError("no RAF open; call open() first")
            if self._foreign is not None:
                if file_type != "jpeg":
                    raise SessionStateError(
                        "a foreign RAF is developed as JPEG only"
                    )
                recipe = self._foreign_recipe(recipe, self._foreign)
            profile = apply_file_type(
                apply_recipe(self._base_profile, recipe), file_type
            )
            self._camera.set_profile(profile)
            self._camera.trigger_conversion(full_resolution=full_resolution)
            result = cast("bytes", self._camera.wait_for_result(self._timeout))
            if self._foreign is not None:
                result = self._foreign.finish(
                    result, full_resolution=full_resolution
                )
            return result

    def render_thumb(self, recipe: Recipe) -> bytes:
        """Apply a recipe and render a small preview thumbnail.

        Renders the camera's fast preview but downloads only its
        thumbnail. On the X-E5 that is a 640x480 letterboxed JPEG of ~40 KB in
        ~12 ms, against a 4 MB preview. rawji falls back to the full
        preview download on bodies where GetThumb is refused.

        Raises:
            SessionStateError: If no RAF is open.
        """
        with self._lock:
            if self._camera is None or self._base_profile is None:
                raise SessionStateError("no RAF open; call open() first")
            if self._foreign is not None:
                recipe = self._foreign_recipe(recipe, self._foreign)
            profile = apply_recipe(self._base_profile, recipe)
            self._camera.set_profile(profile)
            self._camera.trigger_conversion(full_resolution=False)
            result = cast(
                "bytes",
                self._camera.wait_for_result(self._timeout, thumbnail=True),
            )
            if self._foreign is not None:
                result = self._foreign.finish(result, full_resolution=False)
            return result

    @staticmethod
    def _foreign_recipe(recipe: Recipe, foreign: ForeignRaf) -> Recipe:
        """The recipe with the transplant's exposure offset added."""
        if not foreign.ev_offset:
            return recipe
        return replace(recipe, exposure=recipe.exposure + foreign.ev_offset)

    def transfer_bank_recipes(
        self,
        assignments: dict[int, Recipe],
        names: dict[int, str] | None = None,
    ) -> Any:
        """Write recipes into the camera's custom banks over USB."""
        with self._lock:
            self._close_locked()
            return camera_backup.transfer_recipes(
                self._connect_backup,
                self._safe_disconnect,
                assignments,
                names=names,
            )

    def transfer_fs_recipes(self, assignments: dict[int, Recipe]) -> Any:
        """Write recipes into the body's FS1-FSn dial positions over USB."""
        with self._lock:
            self._close_locked()
            return camera_backup.transfer_fs_recipes(
                self._connect_backup,
                self._safe_disconnect,
                assignments,
            )

    def download_settings_backup(self) -> bytes:
        """Download the connected body's settings blob."""
        with self._lock:
            self._close_locked()
            return camera_backup.download_settings(
                self._connect_backup, self._safe_disconnect
            )

    def restore_settings_backup(self, blob: bytes) -> str:
        """Restore a settings blob."""
        with self._lock:
            self._close_locked()
            return camera_backup.restore_settings(
                self._connect_backup, self._safe_disconnect, blob
            )

    def read_bank_names(self) -> tuple[str | None, list[str]]:
        """Return the connected body's model and current bank names."""
        with self._lock:
            self._close_locked()
            model, names = camera_backup.read_bank_names(
                self._connect_backup, self._safe_disconnect
            )
            self._model = model or self._model
            return model, names

    def _connect_backup(self) -> Any:
        """Connect a fresh camera for one backup phase, with one retry."""
        for attempt in (1, 2):
            camera = self._camera_factory()
            with contextlib.suppress(Exception):
                if camera.connect():
                    return camera
            self._safe_disconnect(camera)
            if attempt == 1:
                self._recover(may_release=True)
        raise CameraError(
            "could not connect (is the camera in USB RAW "
            "CONV./BACKUP RESTORE mode?)"
        )

    def close(self) -> None:
        """Disconnect and reset the session (idempotent)."""
        with self._lock:
            self._close_locked()

    def _close_locked(self) -> None:
        """Disconnect and reset session state (caller holds the lock)."""
        if self._camera is not None:
            self._safe_disconnect(self._camera)
        if self._foreign is not None:
            self._foreign.cleanup()
        self._camera = None
        self._base_profile = None
        self._raf_path = None
        self._foreign = None

    @staticmethod
    def _safe_disconnect(camera: Any) -> None:
        """Disconnect a camera, ignoring any teardown errors."""
        with contextlib.suppress(Exception):
            camera.disconnect()

    def __enter__(self) -> CameraSession:
        """Enter the runtime context, returning the session."""
        return self

    def __exit__(self, *exc: object) -> None:
        """Close the session on context exit."""
        self.close()
