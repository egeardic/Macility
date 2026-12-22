from pathlib import Path
from unittest.mock import Mock

from PySide6.QtCore import Q_ARG, QMetaObject, QObject, QPointF, QProcess, Qt, QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from shiboken6 import delete

from macility.modules.system_monitor.controller import SystemMonitorController
from macility.modules.system_monitor.metrics import Snapshot


def test_monitor_controls(qt_app, tmp_path):
    metrics = Mock()
    metrics.sample.return_value = Snapshot(42, 75, 12, 16, 10, gpu=12,
                                           cpu_temperature=65, gpu_temperature=85)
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
        menu = root.findChild(QObject, "systemMenuMetric")
        assert not switch.property("checked")
        gauges = {name: root.findChild(QObject, name + "Gauge") for name in
                  ("cpu", "memory", "gpu", "cpuTemperature", "gpuTemperature")}
        assert all(gauge.property("level") == "Unavailable" for gauge in gauges.values())
        assert all(gauge.property("fullness") == 0 for gauge in gauges.values())
        assert cpu.property("value") == -1
        assert switch.setProperty("checked", True)
        assert QMetaObject.invokeMethod(switch, "toggled")
        assert monitor.running
        assert cpu.property("value") == 42
        assert memory.property("value") == 75
        assert [gauge.property("level") for gauge in gauges.values()] == [
            "Medium", "High", "Low", "Medium", "High",
        ]
        assert [gauge.property("fullness") for gauge in gauges.values()] == [
            0.42, 0.75, 0.12, 0.52, 0.68,
        ]
        assert menu.setProperty("currentIndex", 1)
        assert QMetaObject.invokeMethod(menu, "activated", Q_ARG(int, 1))
        assert monitor.menuMetric == "CPU"
        assert monitor.menuBarText == "CPU 42%"
        monitor.setCardVisible("Memory", False)
        assert not memory.property("visible")
        monitor.setCardVisible("Memory", True)
        assert interval.setProperty("currentIndex", 2)
        assert QMetaObject.invokeMethod(interval, "activated", Q_ARG(int, 2))
        assert monitor.interval == 5
        assert switch.setProperty("checked", False)
        assert QMetaObject.invokeMethod(switch, "toggled")
        assert not monitor.running
        assert cpu.property("value") == -1
        assert all(gauge.property("level") == "Unavailable" for gauge in gauges.values())
    finally:
        monitor.shutdown()
        delete(engine)


def test_dashboard_row_heights(qt_app, tmp_path):
    metrics = Mock()
    metrics.sample.return_value = Snapshot(42, 75, 12, 16, 10, (42,) * 10)
    monitor = SystemMonitorController(tmp_path / "system.json", lambda: metrics)
    monitor.gpu_process = Mock()
    monitor.gpu_process.state.return_value = QProcess.ProcessState.NotRunning
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"controller": monitor})
    qml = Path(__file__).parents[3] / "src/macility/modules/system_monitor/View.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    window = QQuickWindow()
    try:
        root = engine.rootObjects()[0]
        root.setParentItem(window.contentItem())
        root.setWidth(660)
        root.setHeight(1000)
        window.resize(660, 1000)
        window.show()
        monitor.start()
        QTest.qWait(50)
        cpu, memory, gpu, temperature = (
            root.findChild(QObject, name) for name in
            ("cpuMetric", "memoryMetric", "gpuMetric", "temperatureMetric")
        )
        assert cpu.property("height") > 0
        assert cpu.property("height") == memory.property("height")
        assert gpu.property("height") == temperature.property("height")
        handle = root.findChild(QObject, "CPUDragHandle")
        source = handle.mapToScene(QPointF(handle.width() / 2, handle.height() / 2)).toPoint()
        target = memory.mapToScene(QPointF(memory.width() / 2, memory.height() / 2)).toPoint()
        QTest.mousePress(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, source)
        QTest.mouseMove(window, target, 20)
        assert cpu.property("dragging")
        assert memory.property("dropHighlighted")
        QTest.qWait(30)
        assert memory.property("x") < cpu.property("x")
        assert memory.property("slideX") > 0
        assert monitor.visibleCards == ["CPU", "Memory", "GPU", "Temperature"]
        QTest.qWait(230)
        assert memory.property("slideX") == 0
        QTest.mouseRelease(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, target)
        QTest.qWait(250)
        assert monitor.visibleCards == ["Memory", "CPU", "GPU", "Temperature"]
        assert memory.property("x") < cpu.property("x")
        assert cpu.property("height") == memory.property("height")
        assert not cpu.property("dragging")
        gpu_handle = root.findChild(QObject, "GPUDragHandle")
        source = gpu_handle.mapToScene(QPointF(gpu_handle.width() / 2, gpu_handle.height() / 2)).toPoint()
        target = memory.mapToScene(QPointF(memory.width() / 2, memory.height() / 2)).toPoint()
        QTest.mousePress(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, source)
        QTest.mouseMove(window, target, 20)
        QTest.mouseRelease(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, target)
        QTest.qWait(250)
        assert monitor.visibleCards == ["GPU", "Memory", "CPU", "Temperature"]
        assert gpu.property("height") == memory.property("height")
        assert cpu.property("height") == temperature.property("height")
        source = gpu_handle.mapToScene(QPointF(gpu_handle.width() / 2, gpu_handle.height() / 2)).toPoint()
        outside = QPointF(5, 50).toPoint()
        target = cpu.mapToScene(QPointF(cpu.width() / 2, cpu.height() / 2)).toPoint()
        QTest.mousePress(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, source)
        QTest.mouseMove(window, target, 20)
        assert cpu.property("dropHighlighted")
        QTest.qWait(30)
        assert gpu.property("y") > memory.property("y")
        QTest.mouseMove(window, outside, 20)
        QTest.mouseRelease(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, outside)
        assert monitor.visibleCards == ["GPU", "Memory", "CPU", "Temperature"]
        assert not gpu.property("dragging")
        QTest.qWait(250)
        root.setWidth(440)
        QTest.qWait(50)
        assert gpu.property("y") < memory.property("y") < cpu.property("y")
        assert cpu.property("height") == cpu.property("implicitHeight")
        assert memory.property("height") == memory.property("implicitHeight")
    finally:
        monitor.shutdown()
        window.hide()
        delete(engine)
        delete(window)
