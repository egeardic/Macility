import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QProcess

from macility.modules.battery_monitor import energy, metrics, power
from macility.modules.battery_monitor.controller import BatteryMonitorController
from macility.modules.battery_monitor.metrics import Battery, parse_battery, read_battery


@pytest.fixture
def mock_hardware(monkeypatch):
    monkeypatch.setattr(energy, "snapshot", dict)
    monkeypatch.setattr(power, "QProcess", Mock(return_value=Mock(
        state=Mock(return_value=QProcess.ProcessState.NotRunning),
    )))
    power.QProcess.ProcessState = QProcess.ProcessState
    power.QProcess.ExitStatus = QProcess.ExitStatus
    power.QProcess.ProcessError = QProcess.ProcessError


DISCHARGING = {
    "Type": "InternalBattery", "Is Present": True,
    "Current Capacity": 72, "Max Capacity": 200,
    "Power Source State": "Battery Power", "Is Charging": False, "Time to Empty": 133,
}


def test_native_snapshot(monkeypatch):
    api = {name: Mock() for name in metrics._api}
    monkeypatch.setattr(metrics, "_api", api)
    snapshot = object()
    api["IOPSCopyPowerSourcesInfo"].return_value = snapshot
    sources = api["IOPSCopyPowerSourcesList"]
    sources.return_value = [1, 2, 3, 4]
    descriptions = api["IOPSGetPowerSourceDescription"]
    descriptions.side_effect = [
        None, {"Type": "UPS"}, {**DISCHARGING, "Is Present": False}, DISCHARGING,
    ]
    assert read_battery() == Battery(36, "Discharging", "About 2 h 13 min remaining")
    descriptions.assert_called_with(snapshot, 4)
    sources.return_value = None
    assert read_battery() is None
    api["IOPSCopyPowerSourcesInfo"].return_value = None
    with pytest.raises(OSError):
        read_battery()


def test_charge_states():
    ac = {**DISCHARGING, "Power Source State": "AC Power"}
    charging = {**ac, "Is Charging": True, "Time to Full Charge": 25}
    assert parse_battery(charging) == Battery(36, "Charging", "About 25 min until full")
    assert parse_battery({**charging, "Time to Full Charge": -1}).estimate == ""
    assert parse_battery(ac) == Battery(36, "Plugged in · Not charging")
    assert parse_battery({**ac, "Current Capacity": 200}) == Battery(100, "Fully charged")
    assert parse_battery({**ac, "Power Source State": "Unknown"}).state == "Power source unknown"
    for current, maximum in [(0, 0), (-1, 100), (101, 100)]:
        with pytest.raises(ValueError):
            parse_battery({**ac, "Current Capacity": current, "Max Capacity": maximum})


def test_lifecycle(qt_app, tmp_path, mock_hardware):
    path = tmp_path / "battery_monitor.json"
    reader = Mock(side_effect=[None, OSError(), Battery(36, "Charging", "About 50 min until full")])
    monitor = BatteryMonitorController(path, reader)
    monitor.restore()
    assert not monitor.running
    reader.assert_not_called()
    monitor.start()
    monitor.start()
    assert monitor.running and monitor.timer.interval() == 30_000
    assert monitor.status == "No internal battery detected"
    monitor.timer.timeout.emit()
    assert monitor.status == "Battery information unavailable"
    monitor.timer.timeout.emit()
    assert monitor.percent == 36 and monitor.estimate == "About 50 min until full"
    monitor.shutdown()
    assert not monitor.running and monitor.percent == -1 and not monitor.estimate
    restored = BatteryMonitorController(path, reader)
    reader.side_effect = None
    reader.return_value = Battery(80, "Discharging")
    restored.restore()
    assert restored.running and restored.percent == 80
    restored.stop()
    restored.poll()
    assert reader.call_count == 4
    assert not restored.running
    assert json.loads(path.read_text()) == {"enabled": False}
    assert not BatteryMonitorController(path).enabled


def test_settings_errors(qt_app, tmp_path, mock_hardware):
    path = tmp_path / "battery.json"
    path.write_text('{"enabled": "false"}')
    monitor = BatteryMonitorController(path)
    assert not monitor.enabled and "load" in monitor.status
    monitor.path = tmp_path
    monitor.start()
    assert not monitor.running and "save" in monitor.status
    monitor.path = path
    monitor.reader = lambda: None
    monitor.start()
    monitor.path = tmp_path
    monitor.stop()
    assert not monitor.running and "save" in monitor.status


def test_app_snapshot(monkeypatch):
    workspace = Mock()
    monkeypatch.setattr(energy, "NSWorkspace", workspace)
    workspace.sharedWorkspace.return_value.runningApplications.return_value = [
        Mock(activationPolicy=lambda: 0, processIdentifier=lambda: 10, localizedName=lambda: "Code"),
        Mock(activationPolicy=lambda: 1),
        Mock(activationPolicy=lambda: 0, processIdentifier=lambda: 20, localizedName=lambda: "Music"),
    ]

    def usage(pid, version, pointer):
        assert version == 6
        pointer._obj.start = pid * 10
        pointer._obj.energy_nj = pid * 100
        return -1 if pid == 12 else 0

    def children(pid, buffer, size):
        items = {10: [11, 20], 11: [12, 10]}.get(pid, [])
        buffer[:len(items)] = items
        return len(items)

    monkeypatch.setattr(energy, "_libproc", SimpleNamespace(
        proc_pid_rusage=usage, proc_listchildpids=children,
    ))
    assert energy.snapshot() == {
        (10, 100, "Code"): 1000, (11, 110, "Code"): 1100, (20, 200, "Music"): 2000,
    }


def test_recent_power(monkeypatch):
    main, child, other = (1, 1, "Editor"), (2, 1, "Editor"), (3, 1, "Browser")
    samples = iter([
        {}, {main: 100, child: 100, other: 5000, (4, 1, "Old"): 1},
        {main: 1_000_000_100, child: 500_000_100, other: 500_005_000, (4, 2, "New"): 9_000_000_000},
        {main: 0},
    ])
    monkeypatch.setattr(energy, "snapshot", lambda: next(samples))
    monkeypatch.setattr(energy, "time", SimpleNamespace(monotonic_ns=lambda: next(times)))
    times = iter([0, 1, 5_000_000_001, 10_000_000_001])
    tracker = energy.AppEnergy()
    assert "unavailable" in tracker.sample()[1]
    assert "Measuring" in tracker.sample()[1]
    rows, summary = tracker.sample()
    assert rows == [{"name": "Editor", "watts": 0.3}, {"name": "Browser", "watts": 0.1}]
    assert "5 s" in summary
    assert "No measurable" in tracker.sample()[1]


def test_power_profile(qt_app, tmp_path, mock_hardware):
    controller = BatteryMonitorController(tmp_path / "prefs", lambda: Battery(16, "Discharging"))
    mode = controller.powerMode
    process = mode.process
    normal = QProcess.ExitStatus.NormalExit
    profile = b"Battery Power:\n lowpowermode   0\nAC Power:\n lowpowermode 1\n"
    assert power.battery_mode("Battery Power:\n standby 1\nAC Power:\n lowpowermode 1") is None
    mode.toggle()
    mode.finished(0, normal)
    process.start.assert_not_called()
    controller.start()
    process.start.assert_called_once_with("/usr/bin/pmset", ["-g", "custom"])
    process.program.return_value = "/usr/bin/pmset"
    process.readAllStandardOutput.return_value = profile
    mode.finished(0, normal)
    assert mode.status == "Off"
    controller.energy.sample = Mock(return_value=([{"name": "Editor", "watts": 0.3}], "5 s"))
    controller.first_sample.timeout.emit()
    assert controller.energySummary == "5 s"
    assert controller.topApps[0]["name"] == "Editor"
    assert len(controller.suggestions) == 4
    mode.toggle()
    assert "approval" in mode.notice
    assert process.start.call_args.args == ("/usr/bin/osascript", [
        "-e", 'do shell script "/usr/bin/pmset -b lowpowermode 1" with administrator privileges',
    ])
    process.state.return_value = QProcess.ProcessState.Running
    mode.refresh()
    mode.toggle()
    assert process.start.call_count == 2
    process.state.return_value = QProcess.ProcessState.NotRunning
    process.program.return_value = "/usr/bin/osascript"
    mode.finished(0, normal)
    process.program.return_value = "/usr/bin/pmset"
    process.readAllStandardOutput.return_value = profile.replace(b" 0", b" 1")
    mode.finished(0, normal)
    assert mode.status == "On" and not mode.notice
    mode.toggle()
    assert "lowpowermode 0" in process.start.call_args.args[1][1]
    process.program.return_value = "/usr/bin/osascript"
    mode.finished(1, normal)
    assert "cancelled" in mode.notice
    mode.toggle()
    mode.finished(0, normal)
    process.program.return_value = "/usr/bin/pmset"
    mode.finished(1, normal)
    assert "verify" in mode.notice and mode.status == "Unavailable"
    mode.failed(QProcess.ProcessError.Crashed)
    mode.failed(QProcess.ProcessError.FailedToStart)
    assert "Could not open" in mode.notice
    process.state.return_value = QProcess.ProcessState.Running
    controller.stop()
    process.kill.assert_called_once()
    assert not controller.topApps and not controller.first_sample.isActive()
