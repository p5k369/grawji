"""Tests for the per-body capability table."""

import struct

import pytest
from rawji.fuji_enums import ANY_KELVIN_MODELS
from rawji.fuji_profile import create_profile_simple

from grawji.camera.capabilities import (
    _MODEL_CAPABILITIES,
    BASELINE,
    FILM_SIMULATIONS,
    can_carry,
    capabilities_for,
    capabilities_for_model,
    read_iopcode,
)
from grawji.camera.core import FILM_SIM_CODES


def test_film_simulations_match_rawjis_enum():
    """The hand-ordered film-sim tuple covers rawji's enum completely."""
    assert set(FILM_SIMULATIONS) == set(FILM_SIM_CODES)


def test_freeform_kelvin_bodies_match_rawjis_list():
    """The bodies with free Kelvin are exactly the ones rawji lists."""
    freeform = {
        model
        for model, caps in _MODEL_CAPABILITIES.items()
        if caps.wb_temp_freeform
    }
    assert freeform == ANY_KELVIN_MODELS


def _profile_with_iopcode(iopcode: str) -> bytes:
    """Build a full-length profile carrying an IOPCode string."""
    return bytes(create_profile_simple(iopcode=iopcode))


def test_read_iopcode_round_trips():
    """The IOPCode string in the header is read back as an int."""
    assert read_iopcode(_profile_with_iopcode("FF159502")) == 0xFF159502


def test_read_iopcode_handles_short_profile():
    """A too-short profile yields None rather than raising."""
    assert read_iopcode(b"\x1d\x00") is None


def test_read_iopcode_handles_non_hex():
    """A non-hex IOPCode string yields None."""
    bad = bytearray(40)
    struct.pack_into("<H", bad, 0, 0x1D)
    bad[2] = 3  # two chars + terminator
    struct.pack_into("<H", bad, 3, ord("Z"))
    struct.pack_into("<H", bad, 5, ord("Z"))
    assert read_iopcode(bytes(bad)) is None


def test_unknown_model_falls_back_to_xpro2_baseline():
    """An unidentifiable camera gets only the guaranteed feature set."""
    profile = _profile_with_iopcode("FF179504")  # a full XProcessor5 one
    for model in (None, "X-Wowza9000"):
        caps = capabilities_for(profile, model=model)
        assert caps == BASELINE
        assert caps.has_grain_size is False
        assert caps.has_color_chrome is False
        assert caps.has_clarity is False
        assert caps.has_smooth_skin is False
        assert caps.tone_half_step is False
        assert caps.wb_temp_freeform is False
        assert "Acros" in caps.film_simulations
        assert "Eterna" not in caps.film_simulations


def test_xt3_tier_has_color_chrome_but_not_the_xpro3_features():
    """The X-T3/X-T30 sit between gen 3 and the X-Pro3 feature set."""
    caps = capabilities_for(_profile_with_iopcode("FF159501"), model="X-T3")
    assert caps.has_color_chrome is True
    assert caps.has_grain_size is False
    assert caps.has_clarity is False
    assert "Eterna" in caps.film_simulations
    assert "EternaBleach" not in caps.film_simulations


def test_xe5_tier_offers_everything():
    """A full XProcessor5 body enables all wired features."""
    caps = capabilities_for(_profile_with_iopcode("FF179504"), model="X-E5")
    assert caps.has_grain_size is True
    assert caps.has_color_chrome is True
    assert caps.has_color_chrome_blue is True
    assert caps.has_clarity is True
    assert caps.has_smooth_skin is True
    assert caps.tone_half_step is True
    assert caps.wb_temp_freeform is True
    assert "EternaBleach" in caps.film_simulations


@pytest.mark.parametrize(
    "model",
    ["X-T30 II", "X-T30II", "x-t30 ii", "FUJIFILM X-T30 II"],
)
def test_model_normalization_variants(model: str):
    """Spacing, hyphens, case and vendor prefix do not matter."""
    caps = capabilities_for(_profile_with_iopcode("FF159501"), model=model)
    assert caps.has_clarity is True  # the X-T30 II is an X-T4-class body
    assert caps.has_smooth_skin is False


def test_short_profile_narrows_the_table_row():
    """The profile can only narrow: absent slots disable their features."""
    caps = capabilities_for(b"\x00" * 605, model="X-E5")  # X-T3-length
    assert caps.has_clarity is False
    assert caps.has_color_chrome_blue is False
    assert caps.has_smooth_skin is False
    assert caps.has_grain_size is True  # @545 exists on every profile


def test_half_step_follows_fujis_capability_tiers():
    """Half-step tone starts at the X-T4."""
    profile = _profile_with_iopcode("FF159501")
    assert capabilities_for(profile, model="X-T3").tone_half_step is False
    assert capabilities_for(profile, model="X-Pro3").tone_half_step is False
    assert capabilities_for(profile, model="X-T4").tone_half_step is True
    assert capabilities_for(profile, model="X-E5").tone_half_step is True


def test_freeform_kelvin_and_mono_mg_follow_the_xrfc_tiers():
    """Free Kelvin and mono magenta-green start at the X-Pro3 tier."""
    full = _profile_with_iopcode("FF179504")  # long profile, all slots
    assert capabilities_for(full, model="X-T3").wb_temp_freeform is False
    assert capabilities_for(full, model="X-Pro3").wb_temp_freeform is True
    assert capabilities_for(full, model="GFX100").wb_temp_freeform is False
    assert capabilities_for(full, model="X-Pro3").has_mono_mg is True
    short = b"\x00" * 605
    assert capabilities_for(short, model="X-Pro3").has_mono_mg is False


def test_smooth_skin_gaps_follow_the_xrfc_database():
    """X-H2S, X-S20, X-M5 and X-T30 III have no smooth skin."""
    for model in ("X-H2S", "X-S20", "X-M5", "X-T30 III"):
        assert not capabilities_for_model(model).has_smooth_skin
    for model in ("X-H2", "X-T5", "X100VI", "X-E5"):
        assert capabilities_for_model(model).has_smooth_skin


def test_film_simulations_gate_per_body():
    """Each tier offers exactly the sims its body has."""
    profile = _profile_with_iopcode("FF179504")

    x100v = capabilities_for(profile, model="X100V").film_simulations
    assert "ClassicNeg" in x100v
    assert "EternaBleach" not in x100v

    xt4 = capabilities_for(profile, model="X-T4").film_simulations
    assert "EternaBleach" in xt4
    assert "NostalgicNeg" not in xt4

    xe5 = capabilities_for(profile, model="X-E5").film_simulations
    assert "RealaAce" in xe5

    gfx100s = capabilities_for(profile, model="GFX100S").film_simulations
    assert "NostalgicNeg" in gfx100s
    assert "RealaAce" not in gfx100s

    gfx50s = capabilities_for(profile, model="GFX 50S").film_simulations
    assert "ClassicNeg" in gfx50s
    assert "EternaBleach" not in gfx50s


def test_tone_range_is_minus_two_to_plus_four_everywhere():
    """The verified tone floor is -2 on every body."""
    for model in ("X-Pro2", "X-T3", "X-E5", None):
        caps = capabilities_for(_profile_with_iopcode("FF179504"), model=model)
        assert (caps.tone_min, caps.tone_max) == (-2, 4)


def test_bank_slot_counts_per_body():
    """PASM-dial X bodies have 4 banks, PASM GFX 6, everything else 7."""
    for model in ("X-S10", "X-S20", "X-M5"):
        assert capabilities_for_model(model).num_bank_slots == 4
    for model in ("GFX100S", "GFX 50S II", "GFX100 II", "GFX100S II"):
        assert capabilities_for_model(model).num_bank_slots == 6
    for model in ("X100F", "X-T3", "X-H2", "X-T5", "X-E5", "GFX100RF"):
        assert capabilities_for_model(model).num_bank_slots == 7
    assert capabilities_for_model("X-UNKNOWN").num_bank_slots == 7


def test_can_carry_needs_room_and_the_same_filter_family() -> None:
    """A donor fits a carrier body only within its sensor and family."""
    assert can_carry("X-E5", "X-T3", (6240, 4160)) is True
    assert can_carry("X-T3", "X-E5", (7728, 5152)) is False
    assert can_carry("X-T3", "X-T3", (6240, 4160)) is True
    assert can_carry("GFX100S", "X-T3", (6240, 4160)) is False
    assert can_carry("X-T3", "X-T9", (6240, 4160)) is None
    assert can_carry(None, "X-T3", (6240, 4160)) is None
