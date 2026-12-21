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
    assert json.loads(monitor.path.read_text()) == {"enabled": True, "interval": 1}
    monitor.restore()
    assert monitor.running
    monitor.gpu_process.state.return_value = QProcess.ProcessState.Running
    monitor.stop()
    monitor.gpu_process.kill.assert_called_once()
    assert not monitor.running
    assert json.loads(monitor.path.read_text()) == {"enabled": False, "interval": 1}


@pytest.mark.parametrize("data", [
    '{"enabled": "yes", "interval": 2}', '{"enabled": true, "interval": 2.5}',
    '{"enabled": true, "interval": 99}', 'invalid', '{}',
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
