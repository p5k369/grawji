"""Tests for ejecting the camera from the desktop."""

from __future__ import annotations

from typing import Any

import pytest

gi = pytest.importorskip("gi")

from gi.repository import Gio, GLib

from grawji import desktop_mount

NODE = "/dev/bus/usb/001/007"
CAMERA = "gphoto2://04cb_FUJIFILM_X-E5_1234"


class FakeInfo:
    """One directory entry."""

    def __init__(self, name: str, folder: bool) -> None:
        """Name the entry and say whether it is a folder."""
        self._name = name
        self._folder = folder

    def get_name(self) -> str:
        """The entry's name."""
        return self._name

    def get_file_type(self) -> Gio.FileType:
        """Folder or plain file."""
        if self._folder:
            return Gio.FileType.DIRECTORY
        return Gio.FileType.REGULAR


class FakeListing:
    """The listing of one folder."""

    def __init__(self, infos: list[FakeInfo]) -> None:
        """Hold the entries still to hand out."""
        self._infos = list(infos)

    def __iter__(self) -> Any:
        """Walk the entries."""
        return iter(self._infos)

    def next_file(self, _cancellable: Any) -> FakeInfo | None:
        """The next entry, or None at the end."""
        return self._infos.pop(0) if self._infos else None


class FakeFile:
    """A place, with the tree below it when it is a folder."""

    def __init__(self, uri: str, tree: dict[str, Any] | None = None) -> None:
        """Place the file and hang the tree below it."""
        self.uri = uri
        self._tree = tree or {}
        self.unreadable = False

    def equal(self, other: FakeFile) -> bool:
        """Whether both name the same place."""
        return self.uri.rstrip("/") == other.uri.rstrip("/")

    def has_prefix(self, other: FakeFile) -> bool:
        """Whether this place lies below the other."""
        return self.uri.startswith(other.uri.rstrip("/") + "/")

    def enumerate_children(self, *_args: Any) -> FakeListing:
        """List the folder."""
        if self.unreadable:
            raise GLib.Error("the camera went away")
        return FakeListing(
            [
                FakeInfo(name, isinstance(below, dict))
                for name, below in self._tree.items()
            ]
        )

    def get_child(self, name: str) -> FakeFile:
        """The entry of that name."""
        return FakeFile(f"{self.uri.rstrip('/')}/{name}", self._tree[name])


class FakeVolume:
    """A volume the desktop offers for a device file."""

    def __init__(self, node: str, place: str | None) -> None:
        """Tie the volume to a device file and a mount place."""
        self._node = node
        self._place = place

    def get_identifier(self, kind: str) -> str | None:
        """The device file, under the unix-device kind only."""
        return self._node if kind == "unix-device" else None

    def get_activation_root(self) -> FakeFile | None:
        """Where the volume would be mounted."""
        return FakeFile(self._place) if self._place else None


class FakeMount:
    """A mount that answers an unmount the way it was told to."""

    def __init__(
        self,
        uri: str,
        tree: dict[str, Any] | None = None,
        *,
        refuses: str | None = None,
    ) -> None:
        """Mount the tree at uri, refusing an unmount if told so."""
        self.root = FakeFile(uri, tree)
        self._refuses = refuses
        self.flags: list[Any] = []

    def get_root(self) -> FakeFile:
        """The top folder."""
        return self.root

    def unmount_with_operation(
        self, flags: Any, _operation: Any, _cancellable: Any, callback: Any
    ) -> None:
        """Record the request and answer at once."""
        self.flags.append(flags)
        callback(self, None)

    def unmount_with_operation_finish(self, _result: Any) -> bool:
        """The desktop's answer."""
        if self._refuses:
            raise GLib.Error(self._refuses)
        return True


class FakeMonitor:
    """The desktop's view of volumes and mounts."""

    def __init__(self, volumes: list[Any], mounts: list[Any]) -> None:
        """Hold what the desktop knows."""
        self._volumes = volumes
        self._mounts = mounts

    def get_volumes(self) -> list[Any]:
        """All volumes."""
        return self._volumes

    def get_mounts(self) -> list[Any]:
        """All mounts."""
        return self._mounts


RAW_CONV_STORES = {"store_10000001": {}, "store_10000002": {}}
CARD = {"DCIM": {"100_FUJI": {"DSCF0001.RAF": None}}}


def raw_conv_volumes(node: str = NODE) -> list[FakeVolume]:
    """The two stores a body in USB RAW CONV. mode shows."""
    return [
        FakeVolume(node, f"{CAMERA}/store_10000001"),
        FakeVolume(node, f"{CAMERA}/store_10000002"),
    ]


def release(
    monkeypatch: pytest.MonkeyPatch,
    mount: FakeMount | None,
    volumes: list[FakeVolume] | None = None,
) -> bool:
    """Run the release against a faked desktop, callbacks inline."""
    monitor = FakeMonitor(
        raw_conv_volumes() if volumes is None else volumes,
        [FakeMount("file:///run/media/stick"), *([mount] if mount else [])],
    )
    monkeypatch.setattr(desktop_mount, "_monitor", lambda: monitor)
    monkeypatch.setattr(
        desktop_mount.camera_info, "camera_usb_node", lambda: NODE
    )
    return desktop_mount.release_camera(dispatch=lambda work: work(), wait=1)


def test_the_mount_above_the_stores_is_the_cameras() -> None:
    """The stores sit below the mount, nothing links them otherwise."""
    mount = FakeMount(f"{CAMERA}/")
    other = FakeMount("gphoto2://04cb_USB_PTP_Camera_9999/")
    found = desktop_mount.match_mount(raw_conv_volumes(), [other, mount], NODE)
    assert found is mount


def test_a_volume_mounted_at_its_own_place_matches() -> None:
    """Card reader mode has one volume right at the mount."""
    mount = FakeMount(f"{CAMERA}/")
    volumes = [FakeVolume(NODE, f"{CAMERA}/")]
    assert desktop_mount.match_mount(volumes, [mount], NODE) is mount


def test_another_devices_mount_is_not_matched() -> None:
    """A second camera on another device file stays out of it."""
    mount = FakeMount(f"{CAMERA}/")
    volumes = raw_conv_volumes("/dev/bus/usb/001/009")
    assert desktop_mount.match_mount(volumes, [mount], NODE) is None


def test_an_unmounted_camera_has_no_mount() -> None:
    """Volumes alone, as after an eject, match nothing."""
    assert desktop_mount.match_mount(raw_conv_volumes(), [], NODE) is None


def test_empty_stores_show_no_files() -> None:
    """USB RAW CONV. mode: two stores with nothing in them."""
    root = FakeFile(f"{CAMERA}/", RAW_CONV_STORES)
    assert desktop_mount.shows_no_files(root) is True


def test_a_card_shows_files() -> None:
    """Card reader mode: the DCIM folder is not empty."""
    assert desktop_mount.shows_no_files(FakeFile(f"{CAMERA}/", CARD)) is False


def test_a_file_at_the_top_counts() -> None:
    """Anything that is not a folder is a file somebody may want."""
    root = FakeFile(f"{CAMERA}/", {"notes.txt": None})
    assert desktop_mount.shows_no_files(root) is False


def test_an_unreadable_mount_is_not_taken_for_empty() -> None:
    """When in doubt the mount stays."""
    root = FakeFile(f"{CAMERA}/", RAW_CONV_STORES)
    root.unreadable = True
    assert desktop_mount.shows_no_files(root) is False


def test_an_empty_camera_mount_is_ejected_without_force(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The plain unmount, so gvfs can still say no."""
    mount = FakeMount(f"{CAMERA}/", RAW_CONV_STORES)
    assert release(monkeypatch, mount) is True
    assert mount.flags == [Gio.MountUnmountFlags.NONE]


def test_a_mount_with_files_stays(monkeypatch: pytest.MonkeyPatch) -> None:
    """The card in card reader mode is never taken away."""
    mount = FakeMount(f"{CAMERA}/", CARD)
    volumes = [FakeVolume(NODE, f"{CAMERA}/")]
    assert release(monkeypatch, mount, volumes) is False
    assert mount.flags == []


def test_a_refusal_of_the_desktop_is_no_release(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A transfer in flight makes gvfs answer busy."""
    mount = FakeMount(
        f"{CAMERA}/", RAW_CONV_STORES, refuses="File system is busy"
    )
    assert release(monkeypatch, mount) is False


def test_nothing_mounted_is_no_release(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A camera some program holds directly has no mount to eject."""
    assert release(monkeypatch, None) is False


def test_no_camera_is_no_release(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a device file there is nothing to look for."""
    monkeypatch.setattr(
        desktop_mount.camera_info, "camera_usb_node", lambda: None
    )
    assert desktop_mount.release_camera(dispatch=lambda work: work()) is False


def test_a_main_loop_that_never_runs_ends_the_wait(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A headless caller gets no release instead of a hang."""
    monkeypatch.setattr(
        desktop_mount.camera_info, "camera_usb_node", lambda: NODE
    )
    released = desktop_mount.release_camera(
        dispatch=lambda work: None, wait=0.01
    )
    assert released is False
