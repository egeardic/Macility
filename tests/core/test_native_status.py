from unittest.mock import Mock

from PySide6.QtWidgets import QMenu

from macility.core import native_status
from macility.core.tray import LOGO_PATH


def test_native_status(qt_app, monkeypatch):
    menu = QMenu()
    opened = Mock()
    menu.addAction("Open Macility", opened)
    separator = menu.addSeparator()
    action = menu.addAction("System Monitor")
    action.setCheckable(True)
    action.setVisible(False)
    separator.setVisible(False)
    application_class = Mock()
    monkeypatch.setattr(native_status, "NSApplication", application_class)
    status_bar = Mock()
    status_item = status_bar.statusItemWithLength_.return_value
    button = status_item.button.return_value
    bar_class = Mock()
    bar_class.systemStatusBar.return_value = status_bar
    monkeypatch.setattr(native_status, "NSStatusBar", bar_class)
    menu_class = Mock()
    monkeypatch.setattr(native_status, "NSMenu", menu_class)
    item_class = Mock()
    open_item, monitor_item = Mock(), Mock()
    open_item.tag.return_value = 0
    monitor_item.tag.return_value = 2
    item_class.alloc.return_value.initWithTitle_action_keyEquivalent_.side_effect = [
        open_item, monitor_item,
    ]
    monkeypatch.setattr(native_status, "NSMenuItem", item_class)
    image_class = Mock()
    monkeypatch.setattr(native_status, "NSImage", image_class)
    status = native_status.NativeStatusItem(menu, LOGO_PATH)
    application_class.sharedApplication.return_value.setActivationPolicy_.assert_called_once_with(
        native_status.NSApplicationActivationPolicyAccessory
    )
    status_bar.statusItemWithLength_.assert_called_once_with(native_status.NSVariableStatusItemLength)
    assert status.menu.addItem_.call_count == 3
    button.setTitle_.assert_called_with("")
    button.setImage_.assert_called_with(status.logo)
    status.target.activate_(open_item)
    opened.assert_called_once()
    monitor_item.setHidden_.assert_called_with(True)
    item_class.separatorItem.return_value.setHidden_.assert_called_with(True)
    action.setVisible(True)
    separator.setVisible(True)
    monitor_item.setHidden_.assert_called_with(False)
    item_class.separatorItem.return_value.setHidden_.assert_called_with(False)
    status.target.activate_(monitor_item)
    assert action.isChecked()
    monitor_item.setState_.assert_called_with(1)
    action.setVisible(False)
    monitor_item.setHidden_.assert_called_with(True)
    action.setEnabled(False)
    monitor_item.setEnabled_.assert_called_with(False)
    text = "CPU 30%  RAM 75%  GPU 10%  CPU 57°C  GPU 46°C"
    status.setMetrics(text)
    button.setTitle_.assert_called_with(text)
    button.setImage_.assert_called_with(None)
    button.setToolTip_.assert_called_with(text)
    status.setMetrics("")
    button.setTitle_.assert_called_with("")
    button.setImage_.assert_called_with(status.logo)
    button.setToolTip_.assert_called_with("Macility")
    status.hide()
    status.hide()
    status_bar.removeStatusItem_.assert_called_once_with(status_item)
    button.reset_mock()
    status.setMetrics(text)
    button.setTitle_.assert_not_called()
