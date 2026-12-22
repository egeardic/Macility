from pathlib import Path
from unittest.mock import Mock

from PySide6.QtCore import Q_ARG, QElapsedTimer, QMetaObject, QObject, QPointF, QProcess, Qt, QUrl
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


def wait_until(predicate, timeout_ms=3000):
    timer = QElapsedTimer()
    timer.start()
    while not predicate() and timer.elapsed() < timeout_ms:
        QTest.qWait(10)
    assert predicate(), "Timed out waiting for the dashboard layout or animation"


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
    window.setPersistentSceneGraph(False)
    window.setPersistentGraphics(False)
    try:
        root = engine.rootObjects()[0]
        root.setParentItem(window.contentItem())
        root.setWidth(660)
        root.setHeight(1000)
        window.resize(660, 1000)
        window.show()
        monitor.start()
        cpu, memory, gpu, temperature = (
            root.findChild(QObject, name) for name in
            ("cpuMetric", "memoryMetric", "gpuMetric", "temperatureMetric")
        )
        dashboard = cpu.parentItem()
        cards = (cpu, memory, gpu, temperature)

        def wait_for_settle():
            dashboard.ensurePolished()
            wait_until(lambda: not dashboard.property("animatingOrder") and all(
                card.property("slideX") == 0 and card.property("slideY") == 0 for card in cards
            ))

        dashboard.parentItem().ensurePolished()
        dashboard.ensurePolished()
        wait_until(lambda: cpu.property("height") > 0 and memory.property("x") > cpu.property("x"))
        assert cpu.property("height") == memory.property("height")
        assert gpu.property("height") == temperature.property("height")
        handle = root.findChild(QObject, "CPUDragHandle")
        source = handle.mapToScene(QPointF(handle.width() / 2, handle.height() / 2)).toPoint()
        target = memory.mapToScene(QPointF(memory.width() / 2, memory.height() / 2)).toPoint()
        offsets = []

        def record_offset():
            offsets.append(memory.property("slideX"))

        memory.slideXChanged.connect(record_offset)
        try:
            QTest.mousePress(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, source)
            QTest.mouseMove(window, target, 20)
            assert cpu.property("dragging")
            assert memory.property("dropHighlighted")
            assert memory.property("cardIndex") == 0
            assert cpu.property("cardIndex") == 1
            dashboard.ensurePolished()
            wait_until(lambda: memory.property("x") < cpu.property("x"))
            assert any(offset > 0 for offset in offsets)
            assert monitor.visibleCards == ["CPU", "Memory", "GPU", "Temperature"]
            wait_until(lambda: memory.property("slideX") == 0)
        finally:
            memory.slideXChanged.disconnect(record_offset)
        QTest.mouseRelease(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, target)
        wait_for_settle()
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
        wait_for_settle()
        assert monitor.visibleCards == ["GPU", "Memory", "CPU", "Temperature"]
        assert gpu.property("height") == memory.property("height")
        assert cpu.property("height") == temperature.property("height")
        source = gpu_handle.mapToScene(QPointF(gpu_handle.width() / 2, gpu_handle.height() / 2)).toPoint()
        outside = QPointF(5, 50).toPoint()
        target = cpu.mapToScene(QPointF(cpu.width() / 2, cpu.height() / 2)).toPoint()
        QTest.mousePress(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, source)
        QTest.mouseMove(window, target, 20)
        assert cpu.property("dropHighlighted")
        dashboard.ensurePolished()
        wait_until(lambda: gpu.property("y") > memory.property("y"))
        QTest.mouseMove(window, outside, 20)
        QTest.mouseRelease(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, outside)
        assert monitor.visibleCards == ["GPU", "Memory", "CPU", "Temperature"]
        assert not gpu.property("dragging")
        wait_for_settle()
        root.setWidth(440)
        dashboard.parentItem().ensurePolished()
        dashboard.ensurePolished()
        wait_until(lambda: gpu.property("y") < memory.property("y") < cpu.property("y"))
        assert cpu.property("height") == cpu.property("implicitHeight")
        assert memory.property("height") == memory.property("implicitHeight")
    finally:
        monitor.shutdown()
        window.hide()
        window.releaseResources()
        qt_app.processEvents()
        delete(engine)
        delete(window)
