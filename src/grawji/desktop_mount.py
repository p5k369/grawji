"""Taking the camera back from the desktop's file manager."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Iterable
from functools import cache, partial
from typing import Any, TypeVar

import gi

gi.require_version("Gio", "2.0")

from gi.repository import Gio, GLib  # noqa: E402

from grawji import mainloop  # noqa: E402
from grawji.camera import camera_info  # noqa: E402

_LOG = logging.getLogger("grawji")

# How long the worker waits for the desktop to answer, in seconds.
_WAIT_S = 5.0

_ATTRIBUTES = "standard::name,standard::type"

_T = TypeVar("_T")


def match_mount(
    volumes: Iterable[Any], mounts: Iterable[Any], node: str
) -> Any | None:
    """The mount that belongs to a USB device file.

    Args:
        volumes: The volumes the desktop knows.
        mounts: The mounts the desktop knows.
        node: The device file, as in /dev/bus/usb/001/007.

    Returns:
        The mount.
    """
    places = [
        place
        for volume in volumes
        if volume.get_identifier(Gio.VOLUME_IDENTIFIER_KIND_UNIX_DEVICE)
        == node
        and (place := volume.get_activation_root()) is not None
    ]
    for mount in mounts:
        root = mount.get_root()
        if any(
            place.equal(root) or place.has_prefix(root) for place in places
        ):
            return mount
    return None


def shows_no_files(root: Any) -> bool:
    """Whether a mount holds nothing but empty folders at its top.

    Args:
        root: The top folder of the mount.

    Returns:
        False as soon as anything is found.
    """
    try:
        for info in root.enumerate_children(
            _ATTRIBUTES, Gio.FileQueryInfoFlags.NONE, None
        ):
            if info.get_file_type() != Gio.FileType.DIRECTORY:
                return False
            folder = root.get_child(info.get_name())
            inside = folder.enumerate_children(
                _ATTRIBUTES, Gio.FileQueryInfoFlags.NONE, None
            )
            if inside.next_file(None) is not None:
                return False
    except GLib.Error as exc:
        _LOG.info("could not look into the camera's mount: %s", exc.message)
        return False
    return True


def release_camera(
    *, dispatch: mainloop.Dispatch = mainloop.call, wait: float = _WAIT_S
) -> bool:
    """Eject the camera from the desktop when nobody loses anything.

    Args:
        dispatch: Schedules a callback on the main loop.
        wait: Seconds to wait for each answer of the desktop.

    Returns:
        Whether a mount of the camera was released.
    """
    node = camera_info.camera_usb_node()
    if node is None:
        return False
    found = _on_main(dispatch, partial(_find_mount, node), wait)
    if found is None:
        return False
    mount, root = found
    if not shows_no_files(root):
        _LOG.info("the camera's mount shows files, leaving it mounted")
        return False
    return _unmount(dispatch, mount, wait)


@cache
def _monitor() -> Any:
    """The desktop's volume monitor."""
    return Gio.VolumeMonitor.get()


def _find_mount(node: str) -> tuple[Any, Any] | None:
    """The camera's mount and its top folder."""
    monitor = _monitor()
    mount = match_mount(monitor.get_volumes(), monitor.get_mounts(), node)
    if mount is None:
        return None
    return mount, mount.get_root()


def _on_main(
    dispatch: mainloop.Dispatch, work: Callable[[], _T], wait: float
) -> _T | None:
    """Run work on the main loop and hand its result to this thread."""
    results: list[_T] = []
    done = threading.Event()

    def run() -> None:
        try:
            results.append(work())
        finally:
            done.set()

    dispatch(run)
    done.wait(wait)
    return results[0] if results else None


def _unmount(dispatch: mainloop.Dispatch, mount: Any, wait: float) -> bool:
    """Unmount without force and wait for the desktop's answer."""
    released: list[bool] = []
    done = threading.Event()

    def finished(source: Any, result: Any) -> None:
        try:
            released.append(bool(source.unmount_with_operation_finish(result)))
        except GLib.Error as exc:
            _LOG.info("the desktop keeps the camera: %s", exc.message)
        finally:
            done.set()

    def start() -> None:
        mount.unmount_with_operation(
            Gio.MountUnmountFlags.NONE, None, None, finished
        )

    dispatch(start)
    done.wait(wait)
    return bool(released and released[0])
