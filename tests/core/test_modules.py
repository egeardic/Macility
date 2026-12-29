from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QProcess

from macility.core import modules
from macility.modules.battery_monitor import MODULE as BATTERY_MONITOR
from macility.modules.lid_automation import MODULE
from macility.modules.network_monitor import MODULE as NETWORK_MONITOR
from macility.modules.system_monitor import MODULE as SYSTEM_MONITOR
from macility.modules.system_monitor.metrics import Snapshot


def test_discover(monkeypatch):
    assert modules.discover() == [BATTERY_MONITOR, MODULE, NETWORK_MONITOR, SYSTEM_MONITOR]
    monkeypatch.setattr(modules, "iter_modules", lambda _: [
        SimpleNamespace(ispkg=False, name="ordinary_file"),
        SimpleNamespace(ispkg=True, name="lid_automation"),
        SimpleNamespace(ispkg=True, name="lid_automation"),
    ])
    with pytest.raises(ValueError, match="Duplicate"):
        modules.discover()


def test_registry(qt_app, tmp_path):
    with pytest.raises(ValueError, match="No modules"):
        modules.ModuleRegistry([], tmp_path)
    other = replace(MODULE, identifier="other", name="Other")
    registry = modules.ModuleRegistry([MODULE, other], tmp_path)
    assert registry.catalogue == [
        {"name": "Lid Automation", "category": "Automation"},
        {"name": "Other", "category": "Automation"},
    ]
    assert registry.categories == ["All Tools", "System", "Productivity", "Devices", "Automation"]
    all_tools = registry.tools("All Tools")
    assert len(all_tools) == 12
    assert [entry["index"] for entry in registry.tools("Automation")] == [-1, 0, 1]
    assert all(entry["index"] == -1 for entry in registry.tools("System"))
    assert registry.selectedIndex == 0
    assert registry.controller.path == tmp_path / "lid_automation.json"
    assert registry.view.toLocalFile() == str(MODULE.view)
    registry.select(0)
    registry.select(-1)
    registry.select(2)
    assert registry.selectedIndex == 0
    registry.select(1)
    assert registry.controller.path == tmp_path / "other.json"
    registry.restore()
    assert not any(c.running for c in registry.controllers)
    registry.shutdown()


def test_active_tools(qt_app, tmp_path):
    registry = modules.ModuleRegistry([MODULE, SYSTEM_MONITOR], tmp_path)
    lid, monitor = registry.controllers
    sensor = Mock()
    sensor.read_angle.return_value = 100
    lid.sensor_factory = Mock(return_value=sensor)
    metrics = Mock()
    metrics.sample.return_value = Snapshot(25, 50)
    monitor.metrics_factory = lambda: metrics
    monitor.gpu_process = Mock()
    monitor.gpu_process.state.return_value = QProcess.ProcessState.NotRunning
    changed = Mock()
    registry.activeToolsChanged.connect(changed)
    try:
        assert registry.activeTools == []
        monitor.start()
        assert registry.activeTools == [{"name": "System Monitor", "index": 1}]
        monitor.poll()
        changed.assert_called_once()
        lid.start()
        assert registry.activeTools == [
            {"name": "Lid Automation", "index": 0}, {"name": "System Monitor", "index": 1},
        ]
        lid.stop()
        assert registry.activeTools == [{"name": "System Monitor", "index": 1}]
        registry.shutdown()
        assert registry.activeTools == []
        registry.restore()
        assert registry.activeTools == [{"name": "System Monitor", "index": 1}]
        monitor.stop()
        assert registry.activeTools == []
        assert changed.call_count == 6
    finally:
        registry.shutdown()
