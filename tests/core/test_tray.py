from unittest.mock import Mock

from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QSystemTrayIcon

from macility.core.modules import ModuleRegistry
from macility.core.tray import MenuBar, tray_icon
from macility.modules.lid_automation import MODULE


def test_menu(qt_app, tmp_path):
    registry = ModuleRegistry([MODULE], tmp_path)
    controller = registry.controller
    sensor = Mock()
    sensor.read_angle.return_value = 100
    controller.sensor_factory = Mock(return_value=sensor)
    window = Mock()
    assert not tray_icon().isNull()
    tray = MenuBar(qt_app, window, registry)
    try:
        actions = tray.menu.actions()
        actions[0].trigger()
        window.show.assert_called_once()
        assert not actions[1].isVisible()
        assert not actions[2].isChecked()
        assert not actions[2].isVisible()
        controller.start()
        assert actions[1].isVisible()
        assert controller.running and actions[2].isChecked() and actions[2].isVisible()
        actions[2].trigger()
        assert not controller.running and not actions[2].isChecked()
        assert not actions[2].isVisible()
        assert not actions[1].isVisible()
        tray.activate(QSystemTrayIcon.ActivationReason.Trigger)
        tray.activate(QSystemTrayIcon.ActivationReason.Context)
        assert window.show.call_count == 2
    finally:
        tray.tray.hide()
        registry.shutdown()


def test_metric_icon(qt_app, tmp_path):
    from macility.modules.system_monitor import MODULE as monitor_module
    from macility.modules.system_monitor.metrics import Snapshot

    registry = ModuleRegistry([monitor_module], tmp_path)
    controller = registry.controller
    metrics = Mock()
    metrics.sample.return_value = Snapshot(30, 75)
    controller.metrics_factory = lambda: metrics
    tray = MenuBar(qt_app, Mock(), registry)
    try:
        controller.start()
        controller.setMenuMetric("CPU")
        assert tray.metric_text == "CPU 30%"
        assert not tray.tray.icon().isNull()
        controller.stop()
        assert tray.metric_text == ""
    finally:
        tray.tray.hide()
        registry.shutdown()


def test_cocoa_backend(qt_app, tmp_path, monkeypatch):
    from macility.core import tray
    from macility.modules.system_monitor import MODULE as monitor_module
    from macility.modules.system_monitor.metrics import Snapshot

    registry = ModuleRegistry([MODULE, monitor_module], tmp_path)
    controller = registry.controllers[1]
    metrics = Mock()
    metrics.sample.return_value = Snapshot(30, 75)
    controller.metrics_factory = lambda: metrics
    controller.gpu_process = Mock()
    controller.gpu_process.state.return_value = QProcess.ProcessState.NotRunning
    backend = Mock()
    monkeypatch.setattr(tray, "NativeStatusItem", Mock(return_value=backend))
    monkeypatch.setattr(tray.QApplication, "platformName", lambda: "cocoa")
    menu_bar = MenuBar(qt_app, Mock(), registry)
    try:
        assert menu_bar.tray is backend
        tray.NativeStatusItem.assert_called_once_with(menu_bar.menu, tray.LOGO_PATH)
        assert [action.text() for action in menu_bar.menu.actions()
                if action.isVisible() and not action.isSeparator()] == ["Open Macility", "Quit Macility"]
        controller.start()
        assert [action.text() for action in menu_bar.menu.actions()
                if action.isVisible() and not action.isSeparator()] == [
                    "Open Macility", "System Monitor", "Quit Macility",
                ]
        controller.setMenuMetric("CPU")
        backend.setMetrics.assert_called_once_with("CPU 30%")
        controller.stop()
        backend.setMetrics.assert_called_with("")
        assert [action.text() for action in menu_bar.menu.actions()
                if action.isVisible() and not action.isSeparator()] == ["Open Macility", "Quit Macility"]
    finally:
        menu_bar.tray.hide()
        registry.shutdown()
