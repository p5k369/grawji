"""GTK construction smoke tests plus targeted regression checks."""

from __future__ import annotations

from typing import Any

import pytest

gi = pytest.importorskip("gi")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, GLib, GObject, Gtk

from grawji import shortcuts
from grawji.recipe import Recipe
from grawji.recipes import RecipeLibrary
from tests.gui_support import StubManagerHost, pump, walk

pytestmark = pytest.mark.gui


def test_main_window_builds(window: Any) -> None:
    """The main window and its composite children build from .ui cleanly."""
    assert window.preview_view is not None
    assert window.recipe_panel is not None
    assert window.export_button is not None
    assert window._filmstrip.filter_button is window.filter_button
    window._filmstrip._refresh_filter_popover(window.filter_button)
    assert window.filter_button.get_popover() is not None
    # The composite children are the custom template types, proving their
    # own .ui files parsed and registered.
    assert window.preview_view.__gtype_name__ == "GrawjiPreviewView"
    assert window.recipe_panel.__gtype_name__ == "GrawjiRecipePanel"


def test_preview_view_builds_standalone() -> None:
    """PreviewView builds on its own and exposes its expected surface."""
    from grawji.views.preview_view import PreviewView

    view = PreviewView()
    pump()
    assert view.scroll is not None
    view.set_background("canvas-dark")
    view.set_show_histogram(True)
    view.set_status("ready")
    assert view.rotation == 0


def test_the_marks_bar_toggles_and_yields_to_the_crop_editor() -> None:
    """The bar hides on request and whenever the crop editor is open."""
    from grawji.views.preview_view import PreviewView

    view = PreviewView()
    pump()
    assert view.marks_slot.get_visible()
    view.set_show_marks_bar(False)
    assert not view.marks_slot.get_visible()
    view.set_show_marks_bar(True)
    view.crop_overlay.set_visible(True)
    assert not view.marks_slot.get_visible()
    view.crop_overlay.set_visible(False)
    assert view.marks_slot.get_visible()


def test_clipping_toggle_changes_the_shown_pixbuf() -> None:
    """Turning zebras on recomposites the preview."""
    from gi.repository import GdkPixbuf

    from grawji.views.preview_view import PreviewView

    view = PreviewView()
    pump()
    scheduled: list[tuple[Any, int]] = []
    view._schedule_clip = lambda base, gen: scheduled.append((base, gen))

    def run_now(fn: Any) -> int:
        fn()
        return 0

    view._clip_dispatch = run_now
    pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 16, 16)
    pb.fill(0xFFFFFFFF)
    black = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 16, 8)
    black.fill(0x000000FF)
    black.copy_area(0, 0, 16, 8, pb, 0, 8)
    view.show_pixbuf(pb)
    pump()
    clean = view._pixbuf.get_pixels()

    view.clip_button.set_active(True)
    pump()
    assert scheduled
    assert view._pixbuf.get_pixels() == clean
    base, generation = scheduled[-1]
    view._clip_worker(base, generation)
    zebra = view._pixbuf.get_pixels()
    assert zebra != clean

    view.clip_button.set_active(False)
    pump()
    assert view._pixbuf.get_pixels() == clean


def test_recipe_panel_builds_and_signals() -> None:
    """RecipePanel builds and carries its changed/apply-recipe signals."""
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    assert GObject.signal_lookup("changed", type(panel)) != 0
    assert GObject.signal_lookup("apply-recipe", type(panel)) != 0


def test_recipe_panel_provenance_line() -> None:
    """Provenance is empty in-camera, names the recipe otherwise."""
    from dataclasses import replace

    from grawji.recipe import Recipe
    from grawji.settings import FROM_IMAGE_LABEL
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.set_active(Recipe(), FROM_IMAGE_LABEL)
    panel.set_active(panel.get_recipe(), FROM_IMAGE_LABEL)
    assert panel.provenance == ""
    panel.set_active(Recipe(film_simulation="Velvia"), "Summer")
    panel.set_active(panel.get_recipe(), "Summer")
    assert panel.provenance == "grawji recipe: Summer"
    modified = replace(panel.get_recipe(), film_simulation="Acros")
    panel.set_recipe(modified)
    assert panel.provenance == "grawji recipe: Summer (modified)"


def test_recipe_panel_dr_ceiling_note() -> None:
    """The DR row warns only when the selection exceeds the shot's DR."""
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.set_recipe(Recipe(dynamic_range="DR400"))
    panel.set_dr_ceiling("DR200")
    pump()
    assert "DR200" in panel.dr_row.get_subtitle()
    panel.set_recipe(Recipe(dynamic_range="DR200"))
    pump()
    assert panel.dr_row.get_subtitle() == ""
    # No ceiling known: never warns.
    panel.set_recipe(Recipe(dynamic_range="DR400"))
    panel.set_dr_ceiling(None)
    pump()
    assert panel.dr_row.get_subtitle() == ""


def test_ev_never_counts_as_modified() -> None:
    """The per-image EV is not part of the recipe."""
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.set_active(Recipe(film_simulation="Velvia"), "Summer")
    panel.set_active(panel.get_recipe(), "Summer")
    panel.set_exposure(1.0)
    assert not panel.is_modified
    assert panel.provenance == "grawji recipe: Summer"


def test_modified_rows_get_the_tint() -> None:
    """Only rows that diverge from the applied recipe are tinted."""
    from dataclasses import replace

    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.set_active(Recipe(film_simulation="Velvia"), "Summer")
    assert not panel.film_row.has_css_class("recipe-modified")
    panel.set_recipe(
        replace(panel.get_recipe(), film_simulation="Acros", clarity=2)
    )
    assert panel.film_row.has_css_class("recipe-modified")
    assert panel._clarity_row.has_css_class("recipe-modified")
    assert not panel.dr_row.has_css_class("recipe-modified")
    panel.set_active(panel.get_recipe(), "Autumn")
    assert not panel.film_row.has_css_class("recipe-modified")
    assert not panel._clarity_row.has_css_class("recipe-modified")


def test_unsaved_recipe_arms_the_guards_without_row_marks() -> None:
    """A pasted recipe needs saving but shows no per-row edits."""
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.set_active(
        Recipe(film_simulation="Velvia"), "Kodachrome 64", unsaved=True
    )
    assert panel.needs_save
    assert not panel.is_modified
    assert not panel.film_row.has_css_class("recipe-modified")
    assert "(unsaved)" in panel.recipe_group.get_description()
    panel.set_active(panel.get_recipe(), "Kodachrome 64")
    assert not panel.needs_save


def test_panel_starts_unmodified() -> None:
    """A fresh panel must not count its own defaults as edits."""
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    assert not panel.is_modified


def test_grain_size_clamped_without_grain_size_support() -> None:
    """Gen3/4 bodies ignore the Large grain codes, so never report Large."""
    from grawji.camera.capabilities import capabilities_for_model
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.apply_capabilities(capabilities_for_model("X100F"))
    panel.set_recipe(Recipe(grain="Strong", grain_size="Large"))
    assert panel.get_recipe().grain_size == "Small"
    panel.apply_capabilities(capabilities_for_model("X-E5"))
    panel.set_recipe(Recipe(grain="Strong", grain_size="Large"))
    assert panel.get_recipe().grain_size == "Large"


def test_set_active_is_never_born_modified() -> None:
    """Row normalization must not count as a user edit."""
    from grawji.camera.capabilities import capabilities_for_model
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.apply_capabilities(capabilities_for_model("X-Pro2"))
    panel.set_active(Recipe(film_simulation="RealaAce"), "Reala look")
    assert not panel.is_modified


def test_modified_recipe_survives_image_open(
    window: Any, monkeypatch: Any
) -> None:
    """Unsaved recipe edits carry across image switches."""
    from dataclasses import replace

    renders: list[int] = []
    monkeypatch.setattr(window._render, "render", lambda: renders.append(1))
    panel = window.recipe_panel
    panel.set_active(panel.get_recipe(), "Summer")
    panel.set_recipe(replace(panel.get_recipe(), film_simulation="Acros"))
    assert panel.is_modified
    window._on_opened()
    assert panel.active_label == "Summer"
    assert panel.is_modified
    assert renders == [1]


def test_edits_do_not_carry_when_the_setting_is_off(
    window: Any, monkeypatch: Any
) -> None:
    """With carry_edits off the next image gets no carried recipe."""
    from dataclasses import replace

    from grawji.views import window as window_module

    monkeypatch.setattr(window._render, "render", lambda: None)
    seen: dict[str, Any] = {}
    real_plan_open = window_module.plan_open

    def spy(**kwargs: Any) -> Any:
        seen.update(kwargs)
        return real_plan_open(**kwargs)

    monkeypatch.setattr(window_module, "plan_open", spy)
    panel = window.recipe_panel
    panel.set_active(panel.get_recipe(), "Summer")
    panel.set_recipe(replace(panel.get_recipe(), film_simulation="Acros"))
    assert panel.is_modified
    window._settings.carry_edits = False
    window._on_opened()
    assert seen["carry"] is None
    window._settings.carry_edits = True
    window._on_opened()
    assert seen["carry"] is not None


def test_no_carry_mode_persists_edits_to_the_sidecar(
    window: Any, monkeypatch: Any, tmp_path: Any
) -> None:
    """Without carrying, edits land in the RAF's sidecar on leaving."""
    from dataclasses import replace

    from grawji import sidecar

    monkeypatch.setattr(window._render, "render", lambda: None)
    panel = window.recipe_panel
    panel.set_active(panel.get_recipe(), "Summer")
    panel.set_recipe(replace(panel.get_recipe(), film_simulation="Acros"))
    raf = tmp_path / "a.RAF"
    raf.write_bytes(b"raf")
    window._raf_path = raf
    window._settings.carry_edits = False
    window._persist_recipe_edits()
    stored = sidecar.load_recipe(raf)
    assert stored is not None
    assert stored.film_simulation == "Acros"
    assert stored.exposure == 0.0
    # With carrying on, nothing is stamped onto the image.
    other = tmp_path / "b.RAF"
    other.write_bytes(b"raf")
    window._raf_path = other
    window._settings.carry_edits = True
    window._persist_recipe_edits()
    assert sidecar.load_recipe(other) is None


def test_open_passes_the_sidecar_recipe_to_the_plan(
    window: Any, monkeypatch: Any, tmp_path: Any
) -> None:
    """An image with stored edits opens with them, not as shot."""
    from grawji import sidecar
    from grawji.views import window as window_module

    monkeypatch.setattr(window._render, "render", lambda: None)
    raf = tmp_path / "a.RAF"
    raf.write_bytes(b"raf")
    sidecar.save_recipe(raf, Recipe(film_simulation="Acros", shadows=2.0))
    window._raf_path = raf
    window._settings.carry_edits = False
    seen: dict[str, Any] = {}
    real_plan_open = window_module.plan_open

    def spy(**kwargs: Any) -> Any:
        seen.update(kwargs)
        return real_plan_open(**kwargs)

    monkeypatch.setattr(window_module, "plan_open", spy)
    window._on_opened()
    assert seen["stored"] is not None
    assert seen["stored"].film_simulation == "Acros"
    assert seen["carry"] is None


def test_open_raf_routes_files_and_folders(
    window: Any, monkeypatch: Any, tmp_path: Any
) -> None:
    """A folder argument scans, a file scans its folder and selects."""
    scans: list[str] = []
    selected: list[str] = []
    monkeypatch.setattr(window, "_scan_folder", scans.append)
    monkeypatch.setattr(window._foldertree, "reveal_path", lambda _p: None)

    def fake_select(path: str) -> bool:
        selected.append(path)
        return True

    monkeypatch.setattr(window._filmstrip, "select_path", fake_select)
    window.open_raf(str(tmp_path))
    assert scans == [str(tmp_path)]
    assert selected == []
    raf = tmp_path / "a.RAF"
    raf.write_bytes(b"raf")
    window.open_raf(str(raf))
    assert scans == [str(tmp_path), str(tmp_path)]
    assert selected == [str(raf)]


def _manager(tmp_path: Any) -> Any:
    """A RecipeManagerDialog over a library holding ampersand names."""
    from grawji.views.recipe_manager import RecipeManagerDialog

    library = RecipeLibrary(tmp_path / "recipes.json")
    library.add("R&D", Recipe(film_simulation="Acros"), folder="B&W")
    dialog = RecipeManagerDialog(library=library, host=StubManagerHost())
    pump()
    return dialog


def test_recipe_manager_escapes_ampersand_names(tmp_path: Any) -> None:
    """Folder and recipe names with '&' render literally, not as markup.

    A folder group title is always Pango markup, so it must be escaped.
    A recipe row disables markup instead and keeps the raw title. We check
    the rendered label text a user actually sees, not the stored title,
    since libadwaita versions differ on how the title round-trips. A
    regression that fails to escape "&" breaks Pango markup and the header
    stops rendering that text at all.
    """
    dialog = _manager(tmp_path)
    root = dialog.get_child()
    widgets = walk(root) if root else []

    label_texts = {w.get_text() for w in widgets if isinstance(w, Gtk.Label)}
    assert "B&W" in label_texts, "folder header must render '&' literally"
    assert "R&D" in label_texts, "recipe row must render '&' literally"

    # The recipe row keeps its raw title with markup disabled.
    rows = [w for w in widgets if isinstance(w, Adw.ActionRow)]
    recipe_row = next((r for r in rows if r.get_title() == "R&D"), None)
    assert recipe_row is not None, "recipe row title must be raw text"
    assert recipe_row.get_use_markup() is False


def test_recipe_manager_badges_duplicates(tmp_path: Any) -> None:
    """Recipes sharing a look get a 'duplicate' chip."""
    from grawji.views.recipe_manager import RecipeManagerDialog

    library = RecipeLibrary(tmp_path / "recipes.json")
    library.add("Punchy", Recipe(film_simulation="Velvia", color=2))
    library.add("Vivid", Recipe(film_simulation="Velvia", color=2))
    library.add("Soft", Recipe(film_simulation="Astia"))
    dialog = RecipeManagerDialog(library=library, host=StubManagerHost())
    pump()
    root = dialog.get_child()
    labels = [
        w for w in (walk(root) if root else []) if isinstance(w, Gtk.Label)
    ]
    dup_chips = [
        w for w in labels if w.get_text() == "duplicate" and w.get_visible()
    ]
    assert len(dup_chips) == 2


def test_the_import_button_offers_every_import() -> None:
    """Imports have their own button beside the recipe settings."""
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    panel.set_recipe_menu(["A"], [])
    menu = panel.import_button.get_menu_model()
    section = menu.get_item_link(0, "section")
    actions = [
        section.get_item_attribute_value(item, "action", None).get_string()
        for item in range(section.get_n_items())
    ]
    assert actions == [
        "recipe.import-photo",
        "recipe.import-edit",
        "recipe.import-fp",
        "recipe.paste",
    ]
    picker = panel.recipe_button.get_menu_model()
    labels = [
        picker.get_item_link(0, "section")
        .get_item_attribute_value(item, "label", None)
        .get_string()
        for item in range(picker.get_item_link(0, "section").get_n_items())
    ]
    assert "From a Photo…" not in labels
    fired: list[str] = []
    for signal in ("import-photo", "import-edit", "import-fp", "paste-recipe"):
        panel.connect(signal, lambda *_a, s=signal: fired.append(s))
    for action in ("import-photo", "import-edit", "import-fp", "paste"):
        panel.activate_action(f"recipe.{action}")
    assert fired == [
        "import-photo",
        "import-edit",
        "import-fp",
        "paste-recipe",
    ]


def test_the_edit_match_dialog_follows_a_search() -> None:
    """The dialog shows both images, then offers the found recipe."""
    import numpy as np

    from grawji.look_match import STAGE_LOOK, Match
    from grawji.recipe import Recipe
    from grawji.views.edit_match import EditMatchDialog

    applied: list[Recipe] = []
    started: list[tuple[bool, bool, int | None]] = []
    dialog = EditMatchDialog(
        on_apply=applied.append,
        on_start=lambda skin, texture, budget: started.append(
            (skin, texture, budget)
        ),
    )
    pixels = np.zeros((20, 30, 3), np.uint8)
    assert not dialog.start_button.get_sensitive()
    dialog.show_edit(pixels)
    assert dialog.start_button.get_sensitive()
    assert not dialog.texture_row.get_active()
    assert dialog.budget == 900
    dialog.budget_scale.set_value(1234)
    assert dialog.budget == 1200
    dialog.budget_scale.set_value(1600)
    assert dialog.budget is None
    dialog.budget_scale.set_value(600)
    dialog.skin_row.set_active(False)
    dialog.texture_row.set_active(True)
    dialog.start_button.emit("clicked")
    assert started == [(False, True, 600)]
    assert not dialog.skin_row.get_sensitive()
    assert not dialog.texture_row.get_sensitive()
    assert not dialog.budget_row.get_sensitive()
    assert dialog.progress_bar.get_visible()
    dialog.set_cancel(lambda: None)
    dialog.set_estimate(0.25, 150.0)
    assert dialog.progress_bar.get_fraction() == 0.25
    assert dialog.progress_bar.get_text() == "about 2 minutes left"
    dialog.show_view(pixels)
    dialog.set_stage(STAGE_LOOK)
    assert dialog.status_label.get_label() == "Tuning tones and color…"
    found = Recipe(film_simulation="ClassicChrome")
    dialog.set_progress(found, 12)
    assert "Classic Chrome" in dialog.detail_label.get_label()
    assert not dialog.apply_button.get_visible()
    dialog.finish(Match(found, 0.5, 40))
    assert dialog.status_label.get_label() == "Very close to your edit."
    assert dialog.apply_button.get_visible()
    assert dialog.start_button.get_label() == "Search Again"
    assert dialog.skin_row.get_sensitive()
    assert dialog.texture_row.get_sensitive()
    assert not dialog.progress_bar.get_visible()
    dialog.apply_button.emit("clicked")
    assert applied == [found]


def test_the_edit_match_options_fold_away_during_a_search() -> None:
    """The pictures get the options room once a search runs."""
    import numpy as np

    from grawji.look_match import Match
    from grawji.recipe import Recipe
    from grawji.views.edit_match import EditMatchDialog

    dialog = EditMatchDialog(
        on_apply=lambda _recipe: None,
        on_start=lambda _skin, _texture, _budget: None,
    )
    assert dialog.options_revealer.get_reveal_child()
    dialog.show_edit(np.zeros((20, 30, 3), np.uint8))
    dialog.start_button.emit("clicked")
    assert not dialog.options_revealer.get_reveal_child()
    assert not dialog.options_button.get_visible()
    dialog.set_cancel(lambda: None)
    dialog.finish(Match(Recipe(), 0.5, 40))
    assert dialog.options_button.get_visible()
    assert not dialog.options_revealer.get_reveal_child()
    dialog.options_button.set_active(True)
    assert dialog.options_revealer.get_reveal_child()
    dialog.start_button.emit("clicked")
    assert not dialog.options_revealer.get_reveal_child()
    assert not dialog.options_button.get_active()


def test_closing_the_edit_match_dialog_cancels_the_search() -> None:
    """Closing a running search stops it, a finished one does not care."""
    from grawji.views.edit_match import EditMatchDialog

    stopped: list[bool] = []
    dialog = EditMatchDialog(
        on_apply=lambda _recipe: None,
        on_start=lambda _skin, _texture, _budget: None,
        budget=None,
    )
    assert dialog.budget is None
    dialog.set_cancel(lambda: stopped.append(True))
    dialog.emit("closed")
    assert stopped == [True]


def test_recipe_panel_menu_handles_ampersand(tmp_path: Any) -> None:
    """Building the picker menu with '&' names does not crash or garble."""
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    panel.set_recipe_menu(["Plain"], [("B&W", ["R&D"])])
    pump()
    panel.sync_combo("R&D")
    assert panel.recipe_button.get_label() == "R&D"


def test_mono_color_rows_gate_on_bw_and_capability(tmp_path: Any) -> None:
    """Monochromatic Color rows show only for B&W sims the body supports."""
    from grawji.camera.capabilities import Capabilities
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()

    panel.apply_capabilities(
        Capabilities(has_mono_wc=True, has_mono_mg=True, mono_max=18)
    )
    panel.set_recipe(
        Recipe(
            film_simulation="Acros", mono_warm_cool=12, mono_magenta_green=-6
        )
    )
    assert panel._mono_grid_row.get_visible()
    assert not panel._mono_wc_row.get_visible()
    assert panel.get_recipe().mono_warm_cool == 12
    assert panel.get_recipe().mono_magenta_green == -6

    # A color sim hides the grid.
    panel.set_recipe(Recipe(film_simulation="Velvia"))
    assert not panel._mono_grid_row.get_visible()
    assert not panel._mono_wc_row.get_visible()

    # A warm-cool-only body shows the slider, not the grid.
    panel.apply_capabilities(Capabilities(has_mono_wc=True, mono_max=9))
    panel.set_recipe(Recipe(film_simulation="Monochrome", mono_warm_cool=5))
    assert panel._mono_wc_row.get_visible()
    assert not panel._mono_grid_row.get_visible()
    assert panel.get_recipe().mono_warm_cool == 5
    assert panel.get_recipe().mono_magenta_green == 0


def test_wb_temp_freeform_keeps_arbitrary_kelvin(tmp_path: Any) -> None:
    """XProcessor5 keeps a non-preset Kelvin; older bodies snap to a preset."""
    from dataclasses import replace

    from grawji.camera.capabilities import BASELINE
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()

    # Preset mode: 5100K is not a preset, so it snaps away.
    panel.apply_capabilities(BASELINE)
    panel.set_recipe(Recipe(color_temp=5100))
    assert panel.get_recipe().color_temp != 5100

    # Freeform mode (XProcessor5): the exact Kelvin is preserved.
    panel.apply_capabilities(replace(BASELINE, wb_temp_freeform=True))
    panel.set_recipe(Recipe(color_temp=5100))
    assert panel.get_recipe().color_temp == 5100


def test_export_button_stays_wired(window: Any) -> None:
    """The Export button keeps a click handler."""
    signal_id = GObject.signal_lookup("clicked", type(window.export_button))
    handler = GObject.signal_handler_find(
        window.export_button,
        GObject.SignalMatchType.ID,
        signal_id,
        0,
        None,
        None,
        None,
    )
    assert handler != 0, "Export button has no clicked handler"


def test_compare_guard_drops_stale_and_toggled_off(
    window: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A late baseline render is ignored unless still current and enabled."""
    calls: list[Any] = []
    monkeypatch.setattr(
        window.preview_view,
        "set_compare_baseline",
        lambda jpeg: calls.append(("baseline", jpeg)),
    )
    monkeypatch.setattr(
        window.preview_view,
        "set_compare",
        lambda *, on: calls.append(("compare", on)),
    )

    window._generation = 5

    # Stale generation: dropped outright.
    window._render._on_baseline_rendered(4, b"jpeg")
    assert calls == []

    # Current generation but compare toggled off: still dropped.
    window._compare_action.set_state(GLib.Variant.new_boolean(False))
    window._render._on_baseline_rendered(5, b"jpeg")
    assert calls == []

    # Current and enabled: the baseline is fed into the split view.
    window._compare_action.set_state(GLib.Variant.new_boolean(True))
    window._render._on_baseline_rendered(5, b"jpeg")
    assert ("baseline", b"jpeg") in calls
    assert ("compare", True) in calls


def test_undo_takes_a_combo_pick_back_and_redo_restores_it() -> None:
    """A combo choice is one undo step, and redo brings it back."""
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.set_active(Recipe(film_simulation="Provia"), "Summer")
    panel.reset_history()
    assert not panel.can_undo
    changes: list[str] = []
    panel.connect("changed", lambda *_a: changes.append("changed"))
    panel.film_row.set_selected(panel._film_sims.index("Velvia"))
    assert panel.get_recipe().film_simulation == "Velvia"
    assert panel.is_modified
    assert panel.can_undo
    assert panel.undo()
    assert panel.get_recipe().film_simulation == "Provia"
    assert not panel.is_modified
    assert panel.recipe_button.get_label() == "—"
    assert panel.can_redo
    assert panel.redo()
    assert panel.get_recipe().film_simulation == "Velvia"
    assert not panel.redo()
    # The pick, the undo and the redo each ask for a render.
    assert changes == ["changed"] * 3


def test_a_slider_drag_undoes_in_one_step() -> None:
    """Every intermediate slider value folds into one undo entry."""
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.set_active(Recipe(), "Base")
    panel.reset_history()
    for value in (1, 2, 3, 4):
        panel._color_row.set_value(value)
    assert panel.get_recipe().color == 4
    assert panel.undo()
    assert panel.get_recipe().color == 0
    assert not panel.can_undo


def test_undo_crosses_a_recipe_application() -> None:
    """Applying a recipe is a step, so undo brings the edit before it back."""
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.set_active(Recipe(), "Base")
    panel.reset_history()
    panel._sharpness_row.set_value(2)
    panel.set_active(Recipe(film_simulation="Acros"), "Mono")
    panel.set_exposure(1.0)
    assert panel.active_label == "Mono"
    assert panel.undo()
    assert panel.get_recipe().sharpness == 2
    assert panel.get_recipe().exposure == 0.0
    assert panel.active_label == "Base"
    assert panel.is_modified
    assert panel.redo()
    assert panel.active_label == "Mono"
    assert panel.get_recipe().exposure == 1.0
    assert not panel.is_modified


def test_a_fresh_image_starts_the_history_over() -> None:
    """Undo never reaches into the previous image's edits."""
    from grawji.recipe import Recipe
    from grawji.views.recipe_panel import RecipePanel

    panel = RecipePanel()
    pump()
    panel.set_active(Recipe(), "Base")
    panel._color_row.set_value(3)
    panel.set_active(Recipe(), "From image")
    panel.reset_history()
    assert not panel.can_undo
    assert not panel.can_redo
    assert not panel.undo()


def test_the_window_enables_undo_only_with_a_step_to_take(
    window: Any,
) -> None:
    """The undo and redo actions follow the panel's history."""
    from grawji.recipe import Recipe

    undo = window.lookup_action("undo")
    redo = window.lookup_action("redo")
    assert undo is not None and redo is not None
    window.recipe_panel.set_active(Recipe(), "Base")
    window.recipe_panel.reset_history()
    assert not undo.get_enabled()
    assert not redo.get_enabled()
    window.recipe_panel._color_row.set_value(1)
    assert undo.get_enabled()
    assert not redo.get_enabled()
    undo.activate(None)
    assert not undo.get_enabled()
    assert redo.get_enabled()


def test_every_shortcut_names_a_window_action(window: Any) -> None:
    """The registry binds nothing the window does not offer."""
    for name in (*shortcuts.ACCELS, *shortcuts.BARE_KEYS):
        base = name.split("(", 1)[0]
        assert window.lookup_action(base) is not None, name
