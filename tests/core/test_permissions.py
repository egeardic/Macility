from unittest.mock import Mock

import pytest

from macility.core import permissions


@pytest.mark.parametrize("version,expected", [
    ("27.2.1", "Device Control and Data Access"),
    ("27.3", "Accessibility"),
    ("26.1", "Accessibility"),
])
def test_accessibility_settings_name(monkeypatch, version, expected):
    monkeypatch.setattr(permissions.platform, "mac_ver", lambda: (version, (), ""))
    assert permissions.accessibility_settings_name() == expected


@pytest.mark.parametrize("creation", [0, -50])
def test_apple_event_descriptor(monkeypatch, creation):
    services = Mock()
    services.AECreateDesc.return_value = creation
    services.AEDeterminePermissionToAutomateTarget.return_value = -1744
    monkeypatch.setattr(permissions.ctypes, "CDLL", Mock(return_value=services))
    assert permissions.automation_status() == (creation or -1744)
    if creation == 0:
        assert services.AEDeterminePermissionToAutomateTarget.call_args.args[1:] == (
            int.from_bytes(b"prcs"), int.from_bytes(b"kprs"), False
        )
        services.AEDisposeDesc.assert_called_once()
    else:
        services.AEDeterminePermissionToAutomateTarget.assert_not_called()
        services.AEDisposeDesc.assert_not_called()


@pytest.mark.parametrize("status,expected", [
    (0, "Allowed"), (-1743, "Denied"), (-1744, "Permission required"),
    (-600, "System Events is not running"), (-50, "Check unavailable (-50)"),
])
def test_permission_status(monkeypatch, status, expected):
    services = Mock()
    services.AXIsProcessTrusted.return_value = 1
    monkeypatch.setattr(permissions.ctypes, "CDLL", Mock(return_value=services))
    monkeypatch.setattr(permissions, "automation_status", Mock(return_value=status))
    result = permissions.check_lock_permissions()
    assert result.automation == expected
    assert result.accessibility
    assert result.ready == (status == 0)


def test_target_start(monkeypatch):
    services = Mock()
    services.AXIsProcessTrusted.return_value = 0
    monkeypatch.setattr(permissions.ctypes, "CDLL", Mock(return_value=services))
    monkeypatch.setattr(permissions, "automation_status", Mock(side_effect=[-600, -600, 0]))
    monkeypatch.setattr(permissions.time, "sleep", Mock())
    launch = Mock()
    monkeypatch.setattr(permissions.subprocess, "run", launch)
    result = permissions.check_lock_permissions(True)
    assert result.automation == "Allowed"
    assert not result.ready
    assert launch.call_args.args[0][-1] == permissions.SYSTEM_EVENTS_APP
    permissions.time.sleep.assert_called_once_with(0.1)


def test_target_does_not_start(monkeypatch):
    services = Mock()
    services.AXIsProcessTrusted.return_value = 1
    monkeypatch.setattr(permissions.ctypes, "CDLL", Mock(return_value=services))
    monkeypatch.setattr(permissions, "automation_status", Mock(return_value=-600))
    monkeypatch.setattr(permissions.subprocess, "run", Mock())
    monkeypatch.setattr(permissions.time, "sleep", Mock())
    result = permissions.check_lock_permissions(True)
    assert result.automation == "System Events is not running"
    assert result.accessibility is True
    assert not result.ready


def test_automation_failure_preserves_accessibility(monkeypatch):
    services = Mock()
    services.AXIsProcessTrusted.return_value = 1
    monkeypatch.setattr(permissions.ctypes, "CDLL", Mock(return_value=services))
    monkeypatch.setattr(permissions, "automation_status", Mock(side_effect=OSError("unavailable")))
    result = permissions.check_lock_permissions()
    assert result.automation.startswith("Check unavailable")
    assert result.accessibility is True


def test_native_failure(monkeypatch):
    monkeypatch.setattr(permissions.ctypes, "CDLL", Mock(side_effect=OSError("unavailable")))
    result = permissions.check_lock_permissions()
    assert result.automation.startswith("Check unavailable")
    assert not result.ready


@pytest.mark.parametrize("trusted", [0, 1])
def test_request_accessibility(monkeypatch, trusted):
    services = Mock()
    foundation = Mock()
    foundation.CFDictionaryCreate.return_value = 123
    services.AXIsProcessTrustedWithOptions.return_value = trusted
    monkeypatch.setattr(permissions.ctypes, "CDLL", Mock(side_effect=[services, foundation]))
    monkeypatch.setattr(permissions.ctypes.c_void_p, "in_dll",
                        Mock(return_value=permissions.ctypes.c_void_p(1)))
    assert permissions.request_accessibility_permission() is bool(trusted)
    services.AXIsProcessTrustedWithOptions.assert_called_once_with(123)
    foundation.CFRelease.assert_called_once_with(123)


def test_accessibility_request_allocation_failure(monkeypatch):
    services = Mock()
    foundation = Mock()
    foundation.CFDictionaryCreate.return_value = None
    monkeypatch.setattr(permissions.ctypes, "CDLL", Mock(side_effect=[services, foundation]))
    monkeypatch.setattr(permissions.ctypes.c_void_p, "in_dll",
                        Mock(return_value=permissions.ctypes.c_void_p(1)))
    with pytest.raises(OSError, match="Could not prepare"):
        permissions.request_accessibility_permission()
