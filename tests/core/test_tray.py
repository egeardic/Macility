from unittest.mock import Mock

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
        assert not actions[2].isChecked()
        actions[2].trigger()
        assert controller.running and actions[2].isChecked()
        actions[2].trigger()
        assert not controller.running and not actions[2].isChecked()
        tray.activate(QSystemTrayIcon.ActivationReason.Trigger)
        tray.activate(QSystemTrayIcon.ActivationReason.Context)
        assert window.show.call_count == 2
    finally:
        tray.tray.hide()
        registry.shutdown()
