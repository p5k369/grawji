"""Helpers for GUI tests."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import GLib, Gtk


def pump(iterations: int = 100) -> None:
    """Drain pending main-loop work so construction side effects settle."""
    context = GLib.MainContext.default()
    for _ in range(iterations):
        if not context.pending():
            break
        context.iteration(may_block=False)


def walk(widget: Gtk.Widget) -> list[Gtk.Widget]:
    """Return widget and all its descendants, depth first."""
    found = [widget]
    child = widget.get_first_child()
    while child is not None:
        found.extend(walk(child))
        child = child.get_next_sibling()
    return found


class StubManagerHost:
    """A no-op RecipeManagerHost for building the manager dialog alone."""

    def __init__(self, **overrides: object) -> None:
        """Default every member to inert."""
        self.get_capabilities = None
        self.get_model = None
        self.load_bank_names = None
        self.load_bank_recipes = None
        self.import_banks = None
        self.carriers_for = None
        self.add_carrier = None
        self.forget_carrier = None
        self.current_raf = None
        for name, value in overrides.items():
            setattr(self, name, value)

    def __getattr__(self, name: str):
        """Every intent method defaults to a no-op."""
        return lambda *_a, **_k: None
