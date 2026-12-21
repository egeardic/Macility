from pathlib import Path
from unittest.mock import Mock

from PySide6.QtCore import Q_ARG, QMetaObject, QObject, QProcess, QUrl
from PySide6.QtQml import QQmlApplicationEngine
from shiboken6 import delete

from macility.modules.system_monitor.controller import SystemMonitorController
from macility.modules.system_monitor.metrics import Snapshot


def test_monitor_controls(qt_app, tmp_path):
    metrics = Mock()
    metrics.sample.return_value = Snapshot(42, 75, 12, 16, 10)
    monitor = SystemMonitorController(tmp_path / "system.json", lambda: metrics)
    monitor.gpu_process = Mock()
    monitor.gpu_process.state.return_value = QProcess.ProcessState.NotRunning
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"controller": monitor})
    qml = Path(__file__).parents[3] / "src/macility/modules/system_monitor/View.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    try:
        root = engine.rootObjects()[0]
        switch = root.findChild(QObject, "systemMonitoring")
        cpu = root.findChild(QObject, "cpuMetric")
        memory = root.findChild(QObject, "memoryMetric")
        interval = root.findChild(QObject, "systemRefreshInterval")
        assert not switch.property("checked")
        assert cpu.property("value") == -1
        assert switch.setProperty("checked", True)
        assert QMetaObject.invokeMethod(switch, "toggled")
        assert monitor.running
        assert cpu.property("value") == 42
        assert memory.property("value") == 75
        assert interval.setProperty("currentIndex", 2)
        assert QMetaObject.invokeMethod(interval, "activated", Q_ARG(int, 2))
        assert monitor.interval == 5
        assert switch.setProperty("checked", False)
        assert QMetaObject.invokeMethod(switch, "toggled")
        assert not monitor.running
        assert cpu.property("value") == -1
    finally:
        monitor.shutdown()
        delete(engine)
