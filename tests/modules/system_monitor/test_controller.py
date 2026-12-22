import json
from unittest.mock import Mock

import psutil
import pytest
from PySide6.QtCore import QProcess

from macility.modules.system_monitor import controller
from macility.modules.system_monitor.metrics import Snapshot


@pytest.fixture
def monitor(qt_app, tmp_path):
    metrics = Mock()
    metrics.sample.return_value = Snapshot(30, 75, 12, 16, 10)
    obj = controller.SystemMonitorController(tmp_path / "system_monitor.json", lambda: metrics)
    process = Mock()
    process.state.return_value = QProcess.ProcessState.NotRunning
    obj.gpu_process = process
    yield obj
    obj.shutdown()


def test_lifecycle(monitor):
    assert not monitor.running
    assert monitor.status == "Monitoring stopped"
    assert monitor.interval == 2
    assert monitor.gpuInfo == "—"
    monitor.restore()
    monitor.poll()
    monitor.gpu_finished(0, QProcess.ExitStatus.NormalExit)
    monitor.gpu_error(None)
    monitor.setInterval(5)
    monitor.setInterval(5)
    monitor.setInterval(99)
    assert monitor.interval == 5
    monitor.start()
    monitor.start()
    monitor.restore()
    assert monitor.running
    assert monitor.cpu == 30
    assert monitor.memory == 75
    assert monitor.usedMemory == 12
    assert monitor.totalMemory == 16
    assert monitor.cpuCores == 10
    assert monitor.status == "Monitoring active"
    monitor.gpu_process.start.assert_called_once()
    monitor.setInterval(1)
    assert monitor.timer.interval() == 1000
    monitor.shutdown()
    assert not monitor.running
    assert monitor.cpu == -1
    assert json.loads(monitor.path.read_text()) == {"enabled": True, "interval": 1,
                                                     "menu_metric": "Off", "cards": list(controller.CARDS),
                                                     "card_order": list(controller.CARDS)}
    monitor.restore()
    assert monitor.running
    monitor.gpu_process.state.return_value = QProcess.ProcessState.Running
    monitor.stop()
    monitor.gpu_process.kill.assert_called_once()
    assert not monitor.running
    assert json.loads(monitor.path.read_text()) == {"enabled": False, "interval": 1,
                                                     "menu_metric": "Off", "cards": list(controller.CARDS),
                                                     "card_order": list(controller.CARDS)}


@pytest.mark.parametrize("data", [
    '{"enabled": "yes", "interval": 2}', '{"enabled": true, "interval": 2.5}',
    '{"enabled": true, "interval": 99}', 'invalid', '{}',
    '{"enabled": true, "interval": 2, "menu_metric": "invalid"}',
    '{"enabled": true, "interval": 2, "cards": false}',
    '{"enabled": true, "interval": 2, "cards": ["invalid"]}',
    '{"enabled": true, "interval": 2, "card_order": false}',
    '{"enabled": true, "interval": 2, "card_order": ["CPU", "CPU", "GPU", "Temperature"]}',
])
def test_invalid_settings(qt_app, tmp_path, data):
    path = tmp_path / "settings.json"
    path.write_text(data)
    obj = controller.SystemMonitorController(path)
    assert obj.status.startswith("Could not load settings")
    assert not obj.enabled
    assert obj.interval == 2


def test_saved_settings(qt_app, tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"enabled": true, "interval": 10}')
    obj = controller.SystemMonitorController(path)
    assert obj.enabled and obj.interval == 10
    assert not obj.running


def test_save_failure(monitor, monkeypatch):
    monitor.start()
    monkeypatch.setattr(controller, "write_json", Mock(side_effect=OSError("denied")))
    monitor.setInterval(5)
    assert monitor.interval == 2
    monitor.stop()
    assert not monitor.running
    assert "Could not save" in monitor.status
    monitor.start()
    assert not monitor.running
    assert "Could not save" in monitor.status


@pytest.mark.parametrize("error", [OSError("offline"), psutil.AccessDenied()])
def test_metrics_failure(monitor, error):
    monitor.start()
    monitor.metrics.sample.side_effect = error
    monitor.poll()
    assert monitor.cpu == -1
    assert monitor.status.startswith("Metrics unavailable")
    monitor.metrics.sample.side_effect = None
    monitor.poll()
    assert monitor.cpu == 30


@pytest.mark.parametrize("code,status,data,expected", [
    (0, QProcess.ExitStatus.NormalExit, b'{"SPDisplaysDataType": [{"sppci_model": "M1"}]}', "M1"),
    (1, QProcess.ExitStatus.NormalExit, b'', "GPU information unavailable"),
    (0, QProcess.ExitStatus.CrashExit, b'', "GPU information unavailable"),
    (0, QProcess.ExitStatus.NormalExit, b'invalid', "GPU information unavailable"),
])
def test_gpu(monitor, code, status, data, expected):
    monitor.start()
    monitor.gpu_process.readAllStandardOutput.return_value = data
    monitor.gpu_finished(code, status)
    assert monitor.gpuInfo == expected
    monitor.gpu_error(None)
    assert monitor.gpuInfo == "GPU information unavailable"


def test_display_settings(monitor, monkeypatch):
    assert monitor.menuMetric == "Off"
    assert monitor.menuBarText == ""
    assert monitor.visibleCards == list(controller.CARDS)
    monitor.setMenuMetric("invalid")
    monitor.setMenuMetric("Off")
    monitor.setCardVisible("invalid", True)
    monitor.setCardVisible("CPU", True)
    monitor.setCardVisible("CPU", False)
    assert "CPU" not in monitor.visibleCards
    monitor.setCardVisible("CPU", True)
    monitor.start()
    assert monitor.details["gpuUsage"] == -1
    monitor.setMenuMetric("CPU")
    assert monitor.menuBarText == "CPU 30%"
    monitor.setMenuMetric("All")
    assert monitor.menuBarText == "CPU 30%  RAM 75%  GPU —  CPU —  GPU —"
    for _ in range(70):
        monitor.poll()
    assert len(monitor.samples) == 60
    assert monitor.samples[-1]["cpu"] == 30
    saved = controller.SystemMonitorController(monitor.path)
    assert saved.menuMetric == "All"
    assert saved.visibleCards == list(controller.CARDS)
    monkeypatch.setattr(controller, "write_json", Mock(side_effect=OSError()))
    monitor.setMenuMetric("Memory")
    assert monitor.menuMetric == "All"
    monitor.setCardVisible("Memory", False)
    assert "Memory" in monitor.visibleCards
    monitor.shutdown()
    assert not monitor.samples
    assert monitor.menuBarText == ""


def test_card_order(monitor, monkeypatch):
    initial = list(controller.CARDS)
    assert monitor.visibleCards == initial
    monitor.moveCard("invalid", "CPU")
    monitor.moveCard("CPU", "invalid")
    monitor.moveCard("CPU", "CPU")
    assert monitor.visibleCards == initial
    monitor.moveCard("CPU", "GPU")
    assert monitor.visibleCards == ["Memory", "GPU", "CPU", "Temperature"]
    monitor.setCardVisible("GPU", False)
    monitor.moveCard("Memory", "GPU")
    assert monitor.visibleCards == ["Memory", "CPU", "Temperature"]
    monitor.moveCard("Temperature", "Memory")
    assert monitor.visibleCards == ["Temperature", "Memory", "CPU"]
    monitor.setCardVisible("GPU", True)
    assert monitor.visibleCards == ["Temperature", "GPU", "Memory", "CPU"]
    saved = controller.SystemMonitorController(monitor.path)
    assert saved.visibleCards == monitor.visibleCards
    monkeypatch.setattr(controller, "write_json", Mock(side_effect=OSError()))
    monitor.moveCard("CPU", "Temperature")
    assert monitor.visibleCards == saved.visibleCards
