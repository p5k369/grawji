"""Controller for camera side jobs: bank transfers and name reads."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

import gi

gi.require_version("Gtk", "4.0")


from grawji import mainloop
from grawji.camera.core import CameraSession


class CameraOpsController:
    """Bank reads and recipe-to-camera transfers for the window."""

    def __init__(self, session: CameraSession) -> None:
        """Bind the controller to the camera session."""
        self._session = session

    def download_settings(
        self,
        on_done: Callable[[bytes], Any],
        on_error: Callable[[Exception], Any],
    ) -> None:
        """Download the settings blob on a worker thread."""

        def work() -> None:
            try:
                blob = self._session.download_settings_backup()
            except Exception as exc:
                mainloop.call(on_error, exc)
                return
            mainloop.call(on_done, blob)

        threading.Thread(target=work, daemon=True).start()

    def restore_settings(
        self,
        blob: bytes,
        on_done: Callable[[str], Any],
        on_error: Callable[[Exception], Any],
    ) -> None:
        """Restore a settings blob on a worker thread."""

        def work() -> None:
            try:
                model = self._session.restore_settings_backup(blob)
            except Exception as exc:
                mainloop.call(on_error, exc)
                return
            mainloop.call(on_done, model)

        threading.Thread(target=work, daemon=True).start()

    def load_bank_names(
        self, on_loaded: Callable[[str | None, list[str]], None]
    ) -> None:
        """Read the body's model and bank names on a worker thread."""

        def work() -> None:
            model: str | None = None
            try:
                model, names = self._session.read_bank_names()
            except Exception:
                names = []
            mainloop.call(on_loaded, model, names)

        threading.Thread(target=work, daemon=True).start()

    def load_bank_recipes(
        self,
        on_loaded: Callable[[str | None, list[tuple[str, Any]] | None], None],
    ) -> None:
        """Read the body's bank recipes on a worker thread.

        The bank list arrives as None when the body cannot serve them.
        """

        def work() -> None:
            model: str | None = None
            banks: list[tuple[str, Any]] | None = None
            try:
                model, banks = self._session.read_bank_recipes()
            except Exception:
                banks = None
            mainloop.call(on_loaded, model, banks)

        threading.Thread(target=work, daemon=True).start()

    def run_bank_transfer(
        self,
        recipes: dict[Any, Any],
        names: dict[Any, Any],
        fs_recipes: dict[Any, Any],
        on_done: Callable[[str], None],
        on_error: Callable[[str], None],
    ) -> None:
        """Transfer recipes to the camera's banks and FS dial on a worker."""

        def work() -> None:
            written: list[str] = []
            dropped: set[str] = set()
            model = ""
            try:
                if recipes or names:
                    result = self._session.transfer_bank_recipes(
                        recipes, names
                    )
                    model = result.model or model
                    written += [f"C{i + 1}" for i in result.slots]
                    dropped |= {
                        f for fs in result.dropped.values() for f in fs
                    }
                if fs_recipes:
                    result = self._session.transfer_fs_recipes(fs_recipes)
                    model = result.model or model
                    written += [f"FS{i + 1}" for i in result.slots]
                    dropped |= {
                        f for fs in result.dropped.values() for f in fs
                    }
            except Exception as exc:
                mainloop.call(on_error, f"Bank transfer failed: {exc}")
                return
            slots = ", ".join(written)
            message = (
                f"Wrote recipes to {slots} on the {model}. "
                "The live preview session was closed."
            )
            if dropped:
                message += (
                    " Dropped unsupported: " + ", ".join(sorted(dropped)) + "."
                )
            mainloop.call(on_done, message)

        threading.Thread(target=work, daemon=True).start()
