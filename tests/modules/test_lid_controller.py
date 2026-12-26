import subprocess
from unittest.mock import Mock

import pytest

from macility.modules.lid_automation.behavior import Settings, load_settings, save_settings
from macility.modules.lid_automation.controller import LidController


def make_sensor(angle=100):
    sensor = Mock()
    sensor.read_angle.return_value = angle
    return sensor


def test_lifecycle_and_persistence(qt_app, tmp_path):
    path = tmp_path / "lid.json"
    sensor = make_sensor()
    factory = Mock(return_value=sensor)
    controller = LidController(path, factory)
    assert (controller.threshold, controller.hysteresis, controller.interval) == (45, 5, 1)
    assert controller.dryRun and not controller.running and not controller.armed
    assert callable(controller.event)
    assert controller.angle == -1 and controller.lastEvent == "No events yet"
    controller.restore()
    controller.poll()
    factory.assert_not_called()
    assert controller.configure(40, 4, 2, True)
    controller.start()
    controller.start()
    controller.restore()
    assert controller.running and controller.armed and controller.angle == 100
    assert controller.status == "Sensor connected"
    factory.assert_called_once()
    assert load_settings(path).enabled
    sensor.read_angle.return_value = 39
    controller.poll()
    assert controller.lastEvent == "Dry run: screen would lock"
    assert not controller.armed
    controller.shutdown()
    assert not controller.running and load_settings(path).enabled
    sensor.disconnect.assert_called_once()
    reopened = LidController(path, factory)
    reopened.restore()
    assert reopened.running
    reopened.stop()
    assert not reopened.running and not load_settings(path).enabled
    assert reopened.status == "Monitoring stopped"
    reopened.shutdown()


def test_settings_errors(qt_app, tmp_path, monkeypatch):
    path = tmp_path / "lid.json"
    path.write_text("{")
    controller = LidController(path, Mock())
    assert "could not be loaded" in controller.lastEvent
    assert not controller.configure(0, 5, 1, True)
    assert "Could not save" in controller.lastEvent
    assert controller.threshold == 45
    assert controller.configure(45, 5, 1, True)
    controller.sensor_factory = Mock(return_value=make_sensor())
    controller.start()
    assert controller.configure(50, 5, 2, False)
    assert controller.timer.interval() == 2000
    assert controller.settings.enabled
    monkeypatch.setattr(
        "macility.modules.lid_automation.controller.save_settings",
        Mock(side_effect=OSError("read-only")),
    )
    assert not controller.configure(60, 5, 1, True)
    controller.stop()
    assert not controller.running
    assert "Could not save monitoring state" in controller.lastEvent
    controller.start()
    assert not controller.running


@pytest.mark.parametrize("bad_angle", [None, -1, 181])
def test_sensor_recovery(qt_app, tmp_path, bad_angle):
    first = make_sensor(bad_angle)
    next_sensor = make_sensor()
    factory = Mock(side_effect=[OSError("disconnected"), first, next_sensor])
    controller = LidController(tmp_path / "settings", factory)
    controller.start()
    assert controller.running and controller.angle == -1
    assert "unavailable" in controller.status
    controller.poll()
    first.disconnect.assert_called_once()
    assert not controller.armed
    controller.poll()
    assert controller.armed and controller.angle == 100
    controller.stop()


@pytest.mark.parametrize("failure", [
    None, OSError("denied"), subprocess.TimeoutExpired("lock", 5),
    subprocess.CalledProcessError(1, "lock", stderr=b"Permission denied"),
    subprocess.CalledProcessError(1, "lock"),
])
def test_active_trigger(qt_app, tmp_path, failure):
    path = tmp_path / "settings"
    save_settings(path, Settings(dry_run=False))
    sensor = make_sensor()
    lock = Mock(side_effect=failure)
    controller = LidController(path, lambda: sensor, lock)
    controller.start()
    sensor.read_angle.return_value = 30
    controller.poll()
    controller.poll()
    lock.assert_called_once()
    assert controller.lastEvent.startswith("Lock failed" if failure else "Screen lock requested")
    assert controller.running
    controller.stop()


def test_lock_command(monkeypatch):
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    LidController._lock_screen()
    assert run.call_args.args[0][:2] == ["osascript", "-e"]
    assert run.call_args.kwargs == {"check": True, "timeout": 5, "capture_output": True}


def test_permissions_block_lock_until_ready(qt_app, tmp_path):
    from macility.core.permissions import LockPermissions

    checker = Mock(return_value=LockPermissions("Permission required", False))
    sensor = make_sensor()
    lock = Mock()
    controller = LidController(tmp_path / "lid.json", lambda: sensor, lock, checker)
    assert not controller.permissionsReady
    assert controller.automationPermission == "Permission required"
    assert controller.accessibilityPermission == "Permission required"
    checker.return_value = LockPermissions("Permission required", None)
    controller.checkPermissions()
    assert controller.accessibilityPermission == "Check unavailable"
    checker.return_value = LockPermissions("Permission required", False)
    assert controller.configure(45, 5, 1, False)
    controller.start()
    assert not controller.armed
    sensor.read_angle.return_value = 30
    controller.poll()
    lock.assert_not_called()
    assert "Locking paused" in controller.lastEvent
    checker.return_value = LockPermissions("Allowed", True)
    controller.refreshPermissions()
    controller.checkPermissions()
    assert controller.permissionsReady
    sensor.read_angle.return_value = 100
    controller.poll()
    assert controller.armed
    checker.return_value = LockPermissions("Denied", True)
    sensor.read_angle.return_value = 30
    controller.poll()
    lock.assert_not_called()
    assert not controller.armed
    assert "Locking paused" in controller.lastEvent
    controller.stop()


def test_permission_request_controls(qt_app, tmp_path, monkeypatch):
    from PySide6.QtCore import QProcess

    controller = LidController(tmp_path / "lid.json")
    process = Mock()
    controller.permission_request = process
    process.state.return_value = QProcess.ProcessState.Running
    controller.requestAutomation()
    process.start.assert_not_called()
    process.state.return_value = QProcess.ProcessState.NotRunning
    controller.requestAutomation()
    assert "get name" in process.start.call_args.args[1][1]
    assert "keystroke" not in process.start.call_args.args[1][1]
    controller._permission_request_finished(0, QProcess.ExitStatus.NormalExit)
    assert controller.lastEvent == "Automation permission checked"
    controller._permission_request_finished(1, QProcess.ExitStatus.NormalExit)
    assert "did not succeed" in controller.lastEvent
    controller._permission_request_error(QProcess.ProcessError.FailedToStart)
    assert "Could not request" in controller.lastEvent
    open_url = Mock()
    monkeypatch.setattr(
        "macility.modules.lid_automation.controller.QDesktopServices.openUrl", open_url
    )
    controller.openAccessibilitySettings()
    controller.openAutomationSettings()
    assert open_url.call_args_list[0].args[0].toString().endswith("Privacy_Accessibility")
    assert open_url.call_args_list[1].args[0].toString().endswith("Privacy_Automation")


def test_request_accessibility_controls(qt_app, tmp_path, monkeypatch):
    from macility.core.permissions import LockPermissions

    checker = Mock(return_value=LockPermissions("Allowed", False))
    controller = LidController(tmp_path / "lid.json", permission_checker=checker)
    request = Mock()
    monkeypatch.setattr(
        "macility.modules.lid_automation.controller.request_accessibility_permission", request
    )
    controller.requestAccessibility()
    request.assert_called_once()
    assert "Allow the current Macility app" in controller.lastEvent
    checker.return_value = LockPermissions("Allowed", True)
    controller.requestAccessibility()
    assert controller.lastEvent == "Accessibility is allowed"
    request.side_effect = OSError("unavailable")
    controller.requestAccessibility()
    assert "Could not request Accessibility" in controller.lastEvent


def test_interval_autosave_preserves_armed_state(qt_app, tmp_path):
    sensor = make_sensor()
    controller = LidController(tmp_path / "settings.json", lambda: sensor)
    controller.start()
    assert controller.armed
    assert controller.configure(45, 5, 2, True)
    assert controller.armed
    assert controller.timer.interval() == 2000
    assert load_settings(controller.path).interval == 2
    trigger = controller.trigger
    assert controller.configure(45, 5, 2, True)
    assert controller.trigger is trigger
    controller.stop()


def test_repeated_sensor_error_logs_once(qt_app, tmp_path, caplog):
    factory = Mock(side_effect=OSError("disconnected"))
    controller = LidController(tmp_path / "settings.json", factory)
    controller.start()
    controller.poll()
    assert sum("Sensor unavailable" in record.message for record in caplog.records) == 1
    controller.stop()
