"""Tests for the rawji adapter."""

import struct

import pytest
from rawji.fuji_profile import encode_tone_value

from grawji.camera import core
from grawji.camera.camera_info import CameraInUseError
from grawji.camera.core import (
    OFFSET_FILM_SIM,
    CameraError,
    CameraSession,
    ForeignRafError,
    SessionStateError,
    apply_recipe,
    clamp_dynamic_range,
    film_simulation_byte,
    recipe_from_profile,
    shot_dynamic_range,
)
from grawji.recipe import Recipe

VELVIA_BYTE = 2
ACROS_BYTE = 12

# Profile offsets (PROFILE_PARAMS_OFFSET 513 + index*4) per rawji's layout.
OFF_EXPOSURE = 529
OFF_DYNAMIC_RANGE = 533
OFF_GRAIN = 545
OFF_WB_SHOOTCOND = 553
OFF_WHITE_BALANCE = 557
OFF_WB_SHIFT_R = 561
OFF_WB_SHIFT_B = 565
OFF_WB_COLOR_TEMP = 569
OFF_HIGHLIGHTS = 573
OFF_COLOR = 581
OFF_NOISE_REDUCTION = 589
OFF_COLOR_SPACE = 597
OFF_MONO_WC = 601
OFF_SMOOTH_SKIN = 605
OFF_COLOR_CHROME_BLUE = 609
OFF_MONO_MG = 613
OFF_CLARITY = 617
FULL_PROFILE = 632


def _u32(profile, offset):
    """Read the little-endian uint32 parameter at ``offset``."""
    return struct.unpack("<I", profile[offset : offset + 4])[0]


class FakeCamera:
    """A stand-in for rawji.FujiCamera that records the call sequence."""

    def __init__(self, *, connect_ok=True, fail_on=None, profile=None):
        """Configure connect success, a method to fail on, and a profile."""
        self.calls = []
        self._connect_ok = connect_ok
        self._fail_on = fail_on  # method name that should raise 0x2002
        self._profile = profile if profile is not None else bytes(608)
        self.set_profiles = []
        self.last_full_resolution = None

    def _maybe_fail(self, name):
        """Raise a 0x2002-style error if this method is the failure point."""
        if self._fail_on == name:
            raise RuntimeError("PTP GetDevicePropValue failed: 0x2002")

    def connect(self):
        """Record the call and report the configured connect result."""
        self.calls.append("connect")
        return self._connect_ok

    def send_raf(self, filepath):
        """Record the RAF upload and maybe fail."""
        self.calls.append(("send_raf", filepath))
        self._maybe_fail("send_raf")

    def get_profile(self):
        """Record the profile read, maybe fail, and return the profile."""
        self.calls.append("get_profile")
        self._maybe_fail("get_profile")
        return self._profile

    def set_profile(self, profile):
        """Record the profile that was written."""
        self.calls.append("set_profile")
        self.set_profiles.append(profile)

    def trigger_conversion(self, full_resolution=True):
        """Record the trigger and the requested resolution."""
        self.calls.append(("trigger_conversion", full_resolution))
        self.last_full_resolution = full_resolution

    no_result = False

    def wait_for_result(self, timeout=30, thumbnail=False):
        """Record the wait and return placeholder JPEG bytes."""
        self.calls.append(("wait_for_result", timeout, thumbnail))
        if self.no_result:
            raise TimeoutError(f"Conversion timeout after {timeout} seconds")
        return b"THUMB" if thumbnail else b"JPEG"

    def disconnect(self):
        """Record the disconnect."""
        self.calls.append("disconnect")


def session_for(camera):
    """Build a CameraSession whose factory always returns ``camera``.

    The USB-reset recovery hook is stubbed out so a failure-path test can
    never reset real hardware on the developer's machine.
    """
    return CameraSession(
        camera_factory=lambda: camera,
        usb_reset=lambda: None,
        claimed=lambda: False,
    )


def test_film_simulation_byte_known():
    """Known film-simulation names map to their profile bytes."""
    assert film_simulation_byte("Velvia") == VELVIA_BYTE
    assert film_simulation_byte("Acros") == ACROS_BYTE


def test_film_simulation_byte_unknown():
    """An unknown film-simulation name raises ValueError."""
    with pytest.raises(ValueError, match=r"film simulation"):
        film_simulation_byte("Nope")


# todo: consolidate after rawji update
@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("ClassicNeg", 17),
        ("EternaBleach", 18),
        ("NostalgicNeg", 19),
        ("RealaAce", 20),
    ],
)
def test_film_sims_beyond_rawjis_enum(name, code):
    """The X-E5-verified codes 17-20 encode and decode correctly."""
    assert film_simulation_byte(name) == code
    profile = apply_recipe(bytes(608), Recipe(film_simulation=name))
    assert _u32(profile, OFFSET_FILM_SIM) == code
    assert recipe_from_profile(profile).film_simulation == name


def test_apply_recipe_patches_film_sim():
    """apply_recipe patches the recipe's film simulation into the profile."""
    base = bytes(608)
    patched = apply_recipe(base, Recipe(film_simulation="Velvia"))
    assert patched[OFFSET_FILM_SIM] == VELVIA_BYTE


def test_apply_recipe_patches_enums():
    """White balance uses rawji's enum, DR the raw percentage."""
    base = bytes(608)
    patched = apply_recipe(
        base, Recipe(white_balance="Daylight", dynamic_range="DR400")
    )
    assert _u32(patched, OFF_WHITE_BALANCE) == 4  # WhiteBalance.Daylight
    assert _u32(patched, OFF_WB_SHOOTCOND) == 2  # gating: use manual WB
    # todo: raw percentage, not the 1/2/3 codes upstream rawji still carries
    #  (silently ignored by the engine, pinpox/rawji#16).
    assert _u32(patched, OFF_DYNAMIC_RANGE) == 400


def test_apply_recipe_asshot_leaves_white_balance_untouched():
    """AsShot does not write the WB fields (keeps the RAF's own WB)."""
    base = bytearray(608)
    struct.pack_into("<I", base, OFF_WB_SHOOTCOND, 1)  # native as-shot
    struct.pack_into("<I", base, OFF_WHITE_BALANCE, 7)  # arbitrary marker
    patched = apply_recipe(bytes(base), Recipe(white_balance="AsShot"))
    assert _u32(patched, OFF_WB_SHOOTCOND) == 1
    assert _u32(patched, OFF_WHITE_BALANCE) == 7


def test_apply_recipe_encodes_tone_values():
    """Tone params are scaled by encode_tone_value; negatives wrap to u32."""
    base = bytes(608)
    patched = apply_recipe(base, Recipe(highlights=2, color=-4))
    assert _u32(patched, OFF_HIGHLIGHTS) == encode_tone_value(2)
    expected_color = (1 << 32) + encode_tone_value(-4)
    assert _u32(patched, OFF_COLOR) == expected_color


def test_apply_recipe_encodes_half_step_tones():
    """Half-step tones encode to raw 5s (X-E5-verified 0.5 granularity)."""
    patched = apply_recipe(bytes(608), Recipe(highlights=0.5, shadows=-1.5))
    assert _u32(patched, OFF_HIGHLIGHTS) == 5
    assert _u32(patched, 577) == (1 << 32) - 15  # ShadowTone @577


def test_apply_recipe_encodes_mono_toning_for_bw_sims():
    """Monochromatic Color axes write *10 values at 601/613 on B&W sims."""
    recipe = Recipe(
        film_simulation="AcrosYe", mono_warm_cool=9, mono_magenta_green=-18
    )
    patched = apply_recipe(bytes(FULL_PROFILE), recipe)
    assert _u32(patched, OFF_MONO_WC) == 90
    assert _u32(patched, OFF_MONO_MG) == (1 << 32) - 180


def test_apply_recipe_leaves_mono_slots_alone_on_color_sims():
    """Color sims keep the slots' WB-reference values (dual-use slots)."""
    base = bytearray(FULL_PROFILE)
    struct.pack_into("<I", base, OFF_MONO_WC, 7)
    struct.pack_into("<I", base, OFF_MONO_MG, 8)
    recipe = Recipe(
        film_simulation="Velvia", mono_warm_cool=9, mono_magenta_green=9
    )
    patched = apply_recipe(bytes(base), recipe)
    assert _u32(patched, OFF_MONO_WC) == 7
    assert _u32(patched, OFF_MONO_MG) == 8


def test_apply_recipe_skips_mono_slots_on_short_profiles():
    """A profile too short for the mono slots is not fatal (X-T3 has WC only)."""
    recipe = Recipe(
        film_simulation="AcrosYe", mono_warm_cool=9, mono_magenta_green=9
    )
    patched = apply_recipe(bytes(608), recipe)
    assert _u32(patched, OFF_MONO_WC) == 90  # WC fits a 605-byte layout pad
    assert len(patched) == 608


def test_half_step_tones_round_trip():
    """recipe_from_profile keeps 0.5 steps (rawji's decoder floors them)."""
    recipe = Recipe(highlights=0.5, shadows=-1.5)
    decoded = recipe_from_profile(apply_recipe(bytes(608), recipe))
    assert decoded.highlights == 0.5
    assert decoded.shadows == -1.5


def test_apply_recipe_validates_range():
    """An out-of-range tone value is rejected by rawji.validate_params."""
    with pytest.raises(ValueError, match="Highlights out of range"):
        apply_recipe(bytes(608), Recipe(highlights=10))


def test_apply_recipe_rejects_unknown_names():
    """Unknown white-balance / dynamic-range names raise ValueError."""
    with pytest.raises(ValueError, match=r"white balance"):
        apply_recipe(bytes(608), Recipe(white_balance="Nope"))
    with pytest.raises(ValueError, match=r"dynamic range"):
        apply_recipe(bytes(608), Recipe(dynamic_range="DR999"))


def test_apply_recipe_patches_exposure_and_grain():
    """Exposure encodes as round(EV * 1000); grain uses its enum value."""
    base = bytes(608)
    patched = apply_recipe(base, Recipe(exposure=2 / 3, grain="Strong"))
    assert _u32(patched, OFF_EXPOSURE) == 667  # +2/3 EV, rounded not floored
    assert _u32(patched, OFF_GRAIN) == 3  # GrainEffect.Strong


def test_apply_recipe_negative_exposure_wraps():
    """Negative exposure wraps to unsigned."""
    base = bytes(608)
    patched = apply_recipe(base, Recipe(exposure=-1.0))
    assert _u32(patched, OFF_EXPOSURE) == (1 << 32) - 1000


def test_apply_recipe_patches_wb_shift():
    """WB shift R/B are written raw, with negatives wrapped to u32."""
    base = bytes(608)
    patched = apply_recipe(base, Recipe(wb_shift_r=9, wb_shift_b=-9))
    assert _u32(patched, OFF_WB_SHIFT_R) == 9
    assert _u32(patched, OFF_WB_SHIFT_B) == (1 << 32) - 9


def test_color_temp_only_written_in_temperature_mode():
    """Color temp is written only when white balance is Temperature."""
    base = bytes(608)
    in_temp = apply_recipe(
        base, Recipe(white_balance="Temperature", color_temp=8000)
    )
    assert _u32(in_temp, OFF_WB_COLOR_TEMP) == 8000

    other = apply_recipe(
        base, Recipe(white_balance="Daylight", color_temp=8000)
    )
    assert _u32(other, OFF_WB_COLOR_TEMP) == 0  # untouched base byte


def test_apply_recipe_encodes_noise_reduction():
    """Noise reduction uses its own code table, not the tone encoding."""
    base = bytes(608)
    assert (
        _u32(
            apply_recipe(base, Recipe(noise_reduction=0)), OFF_NOISE_REDUCTION
        )
        == 0x2000
    )
    assert (
        _u32(
            apply_recipe(base, Recipe(noise_reduction=4)), OFF_NOISE_REDUCTION
        )
        == 0x5000
    )
    assert (
        _u32(
            apply_recipe(base, Recipe(noise_reduction=-4)), OFF_NOISE_REDUCTION
        )
        == 0x8000
    )


def test_apply_recipe_patches_color_space():
    """Color space maps sRGB to 1 and Adobe RGB to 2 in the profile."""
    base = bytes(608)
    srgb = apply_recipe(base, Recipe(color_space="sRGB"))
    adobe = apply_recipe(base, Recipe(color_space="AdobeRGB"))
    assert _u32(srgb, OFF_COLOR_SPACE) == 1
    assert _u32(adobe, OFF_COLOR_SPACE) == 2


@pytest.mark.parametrize(
    ("grain", "size", "expected"),
    [
        ("Off", "Small", 1),
        ("Weak", "Small", 2),
        ("Strong", "Small", 3),
        ("Weak", "Large", 4),
        ("Strong", "Large", 5),
    ],
)
def test_apply_recipe_encodes_grain_effect_and_size(grain, size, expected):
    """Grain effect and size fold into the single @545 code."""
    patched = apply_recipe(bytes(608), Recipe(grain=grain, grain_size=size))
    assert _u32(patched, OFF_GRAIN) == expected


@pytest.mark.parametrize(
    ("code", "grain", "size"),
    [(1, "Off", "Small"), (2, "Weak", "Small"), (5, "Strong", "Large")],
)
def test_grain_round_trips_effect_and_size(code, grain, size):
    """recipe_from_profile splits the @545 code back into effect and size."""
    profile = bytearray(608)
    struct.pack_into("<I", profile, OFF_GRAIN, code)
    decoded = recipe_from_profile(bytes(profile))
    assert decoded.grain == grain
    assert decoded.grain_size == size


def test_apply_recipe_patches_smooth_skin():
    """Smooth skin uses the ChromeEffect enum at @605 on a full profile."""
    patched = apply_recipe(bytes(FULL_PROFILE), Recipe(smooth_skin="Strong"))
    assert _u32(patched, OFF_SMOOTH_SKIN) == 3  # ChromeEffect.Strong


def test_apply_recipe_patches_clarity_and_fx_blue():
    """Clarity (x10 @617) and FX Blue (ChromeEffect @609) are written."""
    base = bytes(FULL_PROFILE)
    patched = apply_recipe(base, Recipe(clarity=5, color_chrome_blue="Strong"))
    assert _u32(patched, OFF_CLARITY) == 50
    assert _u32(patched, OFF_COLOR_CHROME_BLUE) == 3  # ChromeEffect.Strong


def test_apply_recipe_clamps_clarity():
    """Out-of-range clarity is clamped to the honored -5..+5."""
    patched = apply_recipe(bytes(FULL_PROFILE), Recipe(clarity=99))
    assert _u32(patched, OFF_CLARITY) == 50


def test_high_index_effects_skipped_on_short_profile():
    """On a short profile clarity/FX Blue are skipped, not fatal."""
    base = bytes(608)  # too short for offsets 605 / 609 / 617
    # Must not raise, and the profile is not extended to reach those slots.
    patched = apply_recipe(
        base,
        Recipe(clarity=5, color_chrome_blue="Strong", smooth_skin="Strong"),
    )
    assert len(patched) == len(base)


def test_clarity_and_fx_blue_round_trip():
    """recipe_from_profile recovers clarity and FX Blue on a full profile."""
    recipe = Recipe(clarity=-3, color_chrome_blue="Weak")
    profile = apply_recipe(bytes(FULL_PROFILE), recipe)
    decoded = recipe_from_profile(profile)
    assert decoded.clarity == -3
    assert decoded.color_chrome_blue == "Weak"


def test_apply_recipe_rejects_short_profile():
    """A profile too short for a parameter offset is rejected."""
    with pytest.raises(ValueError, match="too short"):
        apply_recipe(bytes(100), Recipe(film_simulation="Velvia"))


def test_recipe_round_trips_through_profile():
    """recipe_from_profile is the exact inverse of apply_recipe."""
    recipe = Recipe(
        film_simulation="Velvia",
        white_balance="Temperature",
        dynamic_range="DR400",
        grain="Strong",
        exposure=1.0,
        highlights=2,
        shadows=-1,
        color=3,
        sharpness=-2,
        wb_shift_r=4,
        wb_shift_b=-5,
        color_temp=7000,
        color_space="AdobeRGB",
        noise_reduction=-2,
    )
    profile = apply_recipe(bytes(608), recipe)
    assert recipe_from_profile(profile) == recipe


def test_recipe_from_profile_falls_back_on_unknown_enum():
    """An enum value not in rawji's enum falls back to the default."""
    base = bytearray(apply_recipe(bytes(608), Recipe()))
    struct.pack_into("<I", base, OFF_WHITE_BALANCE, 0xABCD)  # not a WB value
    assert recipe_from_profile(bytes(base)).white_balance == "AsShot"


def test_open_call_order():
    """open() connects, sends the RAF, then reads the profile, in order."""
    cam = FakeCamera()
    session = session_for(cam)
    session.open("/tmp/shot.RAF")
    assert cam.calls == [
        "connect",
        ("send_raf", "/tmp/shot.RAF"),
        "get_profile",
    ]
    assert session.is_open
    assert session.raf_path.name == "shot.RAF"


def test_render_does_not_resend_raf():
    """render() applies the recipe without re-uploading the RAF."""
    cam = FakeCamera()
    session = session_for(cam)
    session.open("/tmp/shot.RAF")
    jpeg = session.render(
        Recipe(film_simulation="Velvia"), full_resolution=False
    )

    assert jpeg == b"JPEG"
    # send_raf happened exactly once - during open, not during render.
    assert sum(c == ("send_raf", "/tmp/shot.RAF") for c in cam.calls) == 1
    # The render patched the film-sim byte into the profile it set.
    assert cam.set_profiles[-1][OFFSET_FILM_SIM] == VELVIA_BYTE
    assert cam.last_full_resolution is False


def test_render_passes_full_resolution_flag():
    """render() forwards the full_resolution flag to the camera."""
    cam = FakeCamera()
    session = session_for(cam)
    session.open("/tmp/shot.RAF")
    session.render(Recipe(), full_resolution=True)
    assert cam.last_full_resolution is True


def test_render_before_open_raises():
    """Rendering before opening a RAF raises SessionStateError."""
    session = session_for(FakeCamera())
    with pytest.raises(SessionStateError):
        session.render(Recipe(), full_resolution=False)


def test_connect_failure_raises_camera_error():
    """A failed connect raises CameraError and leaves the session closed."""
    session = session_for(FakeCamera(connect_ok=False))
    with pytest.raises(CameraError):
        session.open("/tmp/shot.RAF")
    assert not session.is_open


def test_connect_recovers_via_usb_reset():
    """A failed connect triggers one USB reset, then a fresh retry."""
    cameras = [FakeCamera(connect_ok=False), FakeCamera()]
    resets: list[bool] = []
    session = CameraSession(
        camera_factory=lambda: cameras.pop(0),
        usb_reset=lambda: resets.append(True),
        claimed=lambda: False,
    )
    session.open("/tmp/shot.RAF")
    assert resets == [True]
    assert session.is_open


class _WriteTimeoutCamera(FakeCamera):
    """A camera whose RAF upload dies like a wedged USB interface."""

    def send_raf(self, filepath):
        raise RuntimeError("USB write failed: [Errno 110] Operation timed out")


def test_open_write_timeout_recovers_via_usb_reset():
    """A bulk-write timeout during open also gets the reset-and-retry."""
    cameras = [_WriteTimeoutCamera(), FakeCamera()]
    resets: list[bool] = []
    session = CameraSession(
        camera_factory=lambda: cameras.pop(0),
        usb_reset=lambda: resets.append(True),
        claimed=lambda: False,
    )
    session.open("/tmp/shot.RAF")
    assert resets == [True]
    assert session.is_open


def _held_session(cameras, resets, *, claims, release_mount=None):
    """A session whose camera another program holds at first.

    Args:
        cameras: The cameras the factory hands out, in order.
        resets: Collects the USB resets.
        claims: What the claim check answers, call by call.
        release_mount: The eject hook.
    """
    answers = list(claims)

    def claimed():
        return answers.pop(0) if len(answers) > 1 else answers[0]

    return CameraSession(
        camera_factory=lambda: cameras.pop(0),
        usb_reset=lambda: resets.append(True),
        claimed=claimed,
        release_mount=release_mount,
    )


def _ejecting(ejects):
    """An eject hook that logs its call and reports success."""

    def eject():
        ejects.append(True)
        return True

    return eject


def test_a_camera_the_desktop_holds_is_ejected_and_opened():
    """The mount is released, then the retry connects without a reset."""
    resets: list[bool] = []
    ejects: list[bool] = []
    session = _held_session(
        [FakeCamera(connect_ok=False), FakeCamera()],
        resets,
        claims=[True, False],
        release_mount=_ejecting(ejects),
    )
    session.open("/tmp/shot.RAF")
    assert session.is_open
    assert ejects == [True]
    assert resets == []


def test_a_held_camera_that_cannot_be_ejected_is_in_use():
    """No reset and no retry when the desktop keeps the camera."""
    resets: list[bool] = []
    cameras = [FakeCamera(connect_ok=False), FakeCamera()]
    session = _held_session(
        cameras, resets, claims=[True], release_mount=lambda: False
    )
    with pytest.raises(CameraInUseError):
        session.open("/tmp/shot.RAF")
    assert resets == []
    assert len(cameras) == 1
    assert not session.is_open


def test_an_open_nobody_asked_for_never_ejects():
    """The automatic reconnect reports in use and touches nothing."""
    ejects: list[bool] = []
    session = _held_session(
        [FakeCamera(connect_ok=False), FakeCamera()],
        [],
        claims=[True],
        release_mount=_ejecting(ejects),
    )
    with pytest.raises(CameraInUseError):
        session.open("/tmp/shot.RAF", may_release=False)
    assert ejects == []


def test_a_held_camera_without_an_eject_hook_is_in_use():
    """A session nobody gave the hook to reports in use."""
    session = _held_session(
        [FakeCamera(connect_ok=False), FakeCamera()], [], claims=[True]
    )
    with pytest.raises(CameraInUseError):
        session.open("/tmp/shot.RAF")


def test_an_eject_the_desktop_does_not_follow_through_is_in_use(
    monkeypatch,
):
    """The camera staying claimed after the eject ends the attempt."""
    monkeypatch.setattr(core, "_RELEASE_SETTLE_S", 0.0)
    session = _held_session(
        [FakeCamera(connect_ok=False), FakeCamera()],
        [],
        claims=[True],
        release_mount=lambda: True,
    )
    with pytest.raises(CameraInUseError):
        session.open("/tmp/shot.RAF")


def test_foreign_raf_does_not_trigger_usb_reset():
    """A 0x2002 foreign RAF fails fast: the camera is fine, no reset."""
    resets: list[bool] = []
    session = CameraSession(
        camera_factory=lambda: FakeCamera(fail_on="get_profile"),
        usb_reset=lambda: resets.append(True),
        claimed=lambda: False,
    )
    with pytest.raises(ForeignRafError):
        session.open("/tmp/shot.RAF")
    assert resets == []


def test_foreign_raf_raises_and_cleans_up():
    """A 0x2002 error becomes ForeignRafError and the camera disconnects."""
    cam = FakeCamera(fail_on="get_profile")
    session = session_for(cam)
    with pytest.raises(ForeignRafError):
        session.open("/tmp/foreign.RAF")
    assert not session.is_open
    assert "disconnect" in cam.calls  # half-open session cleaned up


def test_close_is_idempotent_and_disconnects():
    """close() disconnects once and is safe to call again."""
    cam = FakeCamera()
    session = session_for(cam)
    session.open("/tmp/shot.RAF")
    session.close()
    session.close()  # second call must not raise
    assert not session.is_open
    assert cam.calls.count("disconnect") == 1


def test_context_manager_closes():
    """Leaving the context manager closes the session."""
    cam = FakeCamera()
    with session_for(cam) as session:
        session.open("/tmp/shot.RAF")
    assert "disconnect" in cam.calls


def test_dr_auto_leaves_the_shot_dr_untouched():
    """dynamic_range="Auto" must not patch the DR slot."""
    from grawji.camera.core import _PARAM_OFFSETS, apply_recipe

    base = bytes(FULL_PROFILE)
    offset = _PARAM_OFFSETS["DynamicRange"]
    patched = apply_recipe(base, Recipe(dynamic_range="Auto"))
    assert patched[offset : offset + 4] == base[offset : offset + 4]
    patched = apply_recipe(base, Recipe(dynamic_range="DR400"))
    assert patched[offset : offset + 4] != base[offset : offset + 4]


def test_render_thumb_requests_the_thumbnail():
    """render_thumb triggers a preview and asks rawji for the thumb."""
    camera = FakeCamera(profile=bytes(FULL_PROFILE))
    session = session_for(camera)
    session.open("/tmp/shot.RAF")
    thumb = session.render_thumb(Recipe())
    assert thumb == b"THUMB"
    assert camera.last_full_resolution is False
    assert ("wait_for_result", 30, True) in camera.calls


def test_render_uses_the_full_download():
    """The full render never asks for the thumbnail variant."""
    camera = FakeCamera(profile=bytes(FULL_PROFILE))
    session = session_for(camera)
    session.open("/tmp/shot.RAF")
    assert session.render(Recipe(), full_resolution=False) == b"JPEG"
    assert ("wait_for_result", 30, False) in camera.calls


def test_render_thumb_without_open_raises():
    """No open RAF means a SessionStateError, like render."""
    session = session_for(FakeCamera())
    with pytest.raises(SessionStateError):
        session.render_thumb(Recipe())


def test_render_thumb_times_out_without_a_result():
    """A rawji conversion timeout propagates to the caller."""
    camera = FakeCamera(profile=bytes(FULL_PROFILE))
    camera.no_result = True
    session = session_for(camera)
    session.open("/tmp/shot.RAF")
    with pytest.raises(TimeoutError):
        session.render_thumb(Recipe())


def _profile_with_dr(percent: int) -> bytes:
    """A 608-byte base profile whose DR slot holds a percentage."""
    from grawji.camera.core import _PARAM_OFFSETS

    base = bytearray(608)
    struct.pack_into("<I", base, _PARAM_OFFSETS["DynamicRange"], percent)
    return bytes(base)


def test_shot_dynamic_range_reads_percentage():
    """The shot's DR is decoded from its profile slot."""
    assert shot_dynamic_range(_profile_with_dr(200)) == "DR200"
    assert shot_dynamic_range(_profile_with_dr(0)) is None
    assert shot_dynamic_range(bytes(100)) is None


def test_clamp_dynamic_range_lowers_to_the_shot():
    """A request above the shot's DR clamps down."""
    dr200 = _profile_with_dr(200)
    assert clamp_dynamic_range(dr200, "DR400") == "DR200"
    assert clamp_dynamic_range(dr200, "DR200") == "DR200"
    assert clamp_dynamic_range(dr200, "DR100") == "DR100"
    assert clamp_dynamic_range(dr200, "Auto") == "Auto"


def test_clamp_dynamic_range_unknown_shot_passes_through():
    """When the shot's DR is unknown, the request is left alone."""
    assert clamp_dynamic_range(_profile_with_dr(0), "DR400") == "DR400"


def test_apply_recipe_clamps_dr_to_the_shot():
    """apply_recipe never writes a DR higher than the RAF was shot at."""
    dr200 = _profile_with_dr(200)
    patched = apply_recipe(dr200, Recipe(dynamic_range="DR400"))
    assert _u32(patched, OFF_DYNAMIC_RANGE) == 200  # clamped, not 400
    patched = apply_recipe(dr200, Recipe(dynamic_range="DR100"))
    assert _u32(patched, OFF_DYNAMIC_RANGE) == 100


class _StandIn:
    """What the transplant opener hands a session for a foreign RAF."""

    def __init__(self, path, ev_offset=0.0):
        self.raf_path = path
        self.ev_offset = ev_offset
        self.finished = []
        self.cleaned = 0

    def finish(self, jpeg, *, full_resolution):
        self.finished.append((jpeg, full_resolution))
        return b"FINISHED"

    def cleanup(self):
        self.cleaned += 1


def _foreign_session(monkeypatch, camera, stand_in, *, header_model="X100F"):
    """A session on an X-E5 that opens RAFs of other bodies via stand_in."""
    monkeypatch.setattr(
        CameraSession, "_read_model", staticmethod(lambda cam: "X-E5")
    )
    monkeypatch.setattr(core.raf, "header_model", lambda path: header_model)
    asked = []

    def open_foreign(path, model):
        asked.append((path, model))
        return stand_in

    session = CameraSession(
        camera_factory=lambda: camera,
        usb_reset=lambda: None,
        open_foreign=open_foreign,
        claimed=lambda: False,
    )
    return session, asked


def test_a_native_raf_never_asks_the_opener(monkeypatch, tmp_path):
    """A RAF whose header names the connected body is uploaded as is."""
    camera = FakeCamera(profile=bytes(629))
    stand_in = _StandIn(tmp_path / "stand-in.RAF")
    session, asked = _foreign_session(
        monkeypatch, camera, stand_in, header_model="FUJIFILM X-E5"
    )
    session.open(tmp_path / "native.RAF")
    assert asked == []
    assert session.foreign is None
    assert ("send_raf", str(tmp_path / "native.RAF")) in camera.calls


def test_a_foreign_raf_is_developed_through_its_stand_in(
    monkeypatch, tmp_path
):
    """The stand-in is uploaded and every render goes through finish."""
    camera = FakeCamera(profile=bytes(629))
    stand_in = _StandIn(tmp_path / "stand-in.RAF", ev_offset=1.0)
    session, asked = _foreign_session(monkeypatch, camera, stand_in)

    session.open(tmp_path / "x100f.RAF")

    assert asked == [(tmp_path / "x100f.RAF", "X-E5")]
    assert session.foreign is stand_in
    assert ("send_raf", str(tmp_path / "stand-in.RAF")) in camera.calls
    assert session.render(Recipe(), full_resolution=True) == b"FINISHED"
    assert session.render_thumb(Recipe()) == b"FINISHED"
    assert stand_in.finished == [(b"JPEG", True), (b"THUMB", False)]
    # the EV offset of the DR compensation reached the profile: +1.0 EV
    assert _u32(camera.set_profiles[0], 529) == 1000
    session.close()
    assert stand_in.cleaned == 1
    assert session.foreign is None


def test_a_foreign_raf_without_a_carrier_is_still_foreign(
    monkeypatch, tmp_path
):
    """The opener answering None keeps the old refusal, naming both bodies."""
    camera = FakeCamera(profile=bytes(629))
    session, _asked = _foreign_session(monkeypatch, camera, None)
    with pytest.raises(ForeignRafError, match=r"X100F.*X-E5"):
        session.open(tmp_path / "x100f.RAF")
    assert "disconnect" in camera.calls
    assert not session.is_open


def test_a_foreign_raf_is_developed_as_jpeg_only(monkeypatch, tmp_path):
    """TIFF and HEIF have no finishing path yet, so they are refused."""
    camera = FakeCamera(profile=bytes(629))
    stand_in = _StandIn(tmp_path / "stand-in.RAF")
    session, _asked = _foreign_session(monkeypatch, camera, stand_in)
    session.open(tmp_path / "x100f.RAF")
    with pytest.raises(SessionStateError, match="JPEG only"):
        session.render(Recipe(), full_resolution=True, file_type="tiff16")


def test_a_failed_upload_cleans_the_stand_in_up(monkeypatch, tmp_path):
    """When the camera refuses the stand-in, the temporary file goes too."""
    camera = FakeCamera(profile=bytes(629), fail_on="send_raf")
    stand_in = _StandIn(tmp_path / "stand-in.RAF")
    session, _asked = _foreign_session(monkeypatch, camera, stand_in)
    with pytest.raises(ForeignRafError):
        session.open(tmp_path / "x100f.RAF")
    assert stand_in.cleaned >= 1


def test_a_failing_opener_is_a_foreign_raf_not_a_usb_fault(
    monkeypatch, tmp_path
):
    """An opener error is reported as foreign and never triggers a reset."""
    camera = FakeCamera(profile=bytes(629))
    monkeypatch.setattr(
        CameraSession, "_read_model", staticmethod(lambda cam: "X-E5")
    )
    monkeypatch.setattr(core.raf, "header_model", lambda path: "X100F")
    resets = []

    def broken(path, model):
        raise RuntimeError("the carrier was shot through a lens")

    session = CameraSession(
        camera_factory=lambda: camera,
        usb_reset=lambda: resets.append(1),
        open_foreign=broken,
        claimed=lambda: False,
    )
    with pytest.raises(ForeignRafError, match="through a lens"):
        session.open(tmp_path / "x100f.RAF")
    assert resets == []
