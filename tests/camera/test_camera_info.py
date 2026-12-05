"""Tests for camera detection and camera-error classification."""

import usb.core
from rawji.fuji_usb import CameraBusyError, RafRejectedError

from grawji.camera.camera_info import (
    detect_camera,
    error_text,
    is_camera_disconnected,
    is_camera_stuck,
    is_foreign_raf,
)


class _FakeDevice:
    """Stand-in for a pyusb device carrying only the product id."""

    def __init__(self, pid):
        self.idProduct = pid


def test_detects_known_body(monkeypatch):
    """A known Fuji product id maps to its friendly name."""
    monkeypatch.setattr(usb.core, "find", lambda **_: _FakeDevice(0x0313))
    assert detect_camera() == "X-E5"


def test_unknown_pid_gets_generic_label(monkeypatch):
    """Any device on the Fuji vendor id is accepted, label is generic."""
    monkeypatch.setattr(usb.core, "find", lambda **_: _FakeDevice(0xFFFF))
    assert detect_camera() == "Camera"


def test_no_device_means_none(monkeypatch):
    """No device on the Fuji vendor id yields None."""
    monkeypatch.setattr(usb.core, "find", lambda **_: None)
    assert detect_camera() is None


def test_usb_error_means_none(monkeypatch):
    """A failing USB backend is reported as no camera, not an error."""

    def _raise(**_):
        raise usb.core.USBError("no backend available")

    monkeypatch.setattr(usb.core, "find", _raise)
    assert detect_camera() is None


def test_stuck_on_timeout():
    """A conversion that never returned means a wedged body."""
    assert is_camera_stuck(TimeoutError()) is True


def test_stuck_on_device_busy():
    """PTP 0x2019 (Device_Busy) after a conversion means a wedged body."""
    assert is_camera_stuck(RuntimeError("PTP error 0x2019")) is True


def test_stuck_on_rawjis_busy_error():
    """The busy error rawji raises counts whatever its message says."""
    assert is_camera_stuck(CameraBusyError("busy")) is True


def test_not_stuck_on_other_errors():
    """Ordinary failures are not misread as a hung camera."""
    assert is_camera_stuck(RuntimeError("PTP error 0x2002")) is False


def test_disconnected_on_vanished_device():
    """Errno 19 from a USB write means the camera is gone."""
    assert is_camera_disconnected(OSError("[Errno 19] No such device")) is True


def test_disconnected_on_failed_connect():
    """A fresh connect that finds nothing means no camera."""
    assert is_camera_disconnected(RuntimeError("could not connect")) is True


def test_not_disconnected_on_other_errors():
    """Ordinary failures are not misread as an unplugged camera."""
    assert is_camera_disconnected(RuntimeError("conversion failed")) is False


def test_foreign_raf_on_general_error():
    """PTP 0x2002 at send/get-profile means a RAF from another body."""
    assert is_foreign_raf(OSError("get_profile failed: 0x2002")) is True


def test_foreign_raf_on_rawjis_rejection_error():
    """The rejection rawji raises counts whatever its message says."""
    assert is_foreign_raf(RafRejectedError("rejected")) is True


def test_foreign_raf_matches_uppercase_code():
    """The code is matched regardless of hex letter case."""
    assert is_foreign_raf(OSError("failed: 0X2002")) is True


def test_not_foreign_raf_on_other_errors():
    """Other PTP failures are not misread as a foreign RAF."""
    busy = RuntimeError("StartRawConversion failed: 0x2019")
    assert is_foreign_raf(busy) is False


def test_a_stuck_camera_is_told_to_power_cycle():
    """A wedged body gets the power cycle advice."""
    heading, detail = error_text(TimeoutError("conversion timed out"))
    assert heading == "Camera not responding"
    assert "off and on again" in detail


def test_an_unplugged_camera_is_told_to_reconnect(monkeypatch):
    """Outside Flatpak a replug is enough."""
    monkeypatch.setattr("grawji.camera.camera_info.IN_FLATPAK", False)
    heading, detail = error_text(OSError("[Errno 19] No such device"))
    assert heading == "Camera disconnected"
    assert "Reconnect it" in detail


def test_an_unplugged_camera_in_flatpak_needs_a_restart(monkeypatch):
    """The sandbox does not see a replugged camera."""
    monkeypatch.setattr("grawji.camera.camera_info.IN_FLATPAK", True)
    _heading, detail = error_text(OSError("[Errno 19] No such device"))
    assert "must be restarted" in detail


def test_any_other_error_shows_its_own_text():
    """An unclassified failure is shown as it is."""
    assert error_text(ValueError("bad profile")) == (
        "Camera error",
        "bad profile",
    )
