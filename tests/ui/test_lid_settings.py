import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QMetaObject, QObject, QUrl
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication
from shiboken6 import delete

from macility.modules.lid_automation.behavior import load_settings
from macility.modules.lid_automation.controller import LidController


class Sensor:
    def read_angle(self):
        return 100

    def disconnect(self):
        pass


def test_settings_autosave_while_monitoring(tmp_path):
    app = QApplication.instance() or QApplication([])
    controller = LidController(tmp_path / "settings.json", Sensor)
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"controller": controller})
    qml = Path(__file__).parents[2] / "src/macility/modules/lid_automation/View.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    try:
        window = engine.rootObjects()[0]
        editors = [
            ("thresholdEditor", "value", 60, "moved"),
            ("hysteresisEditor", "value", 8, "valueModified"),
            ("intervalEditor", "value", 12, "valueModified"),
            ("dryRunEditor", "checked", False, "toggled"),
        ]
        controller.start()
        for name, property_name, value, signal in editors:
            editor = window.findChild(QObject, name)
            assert editor.setProperty(property_name, value)
            assert QMetaObject.invokeMethod(editor, signal)
            controller.poll()
            app.processEvents()
            assert window.findChild(QObject, name).property(property_name) == value
        settings = load_settings(controller.path)
        assert (settings.threshold, settings.hysteresis, settings.interval, settings.dry_run) == (
            60, 8, 3, False
        )
    finally:
        controller.stop()
        delete(engine)


def test_permission_card_only_shows_missing_permissions(qt_app, tmp_path):
    from unittest.mock import Mock

    from macility.core.permissions import LockPermissions

    checker = Mock(return_value=LockPermissions("Allowed", True))
    controller = LidController(tmp_path / "settings.json", Sensor, permission_checker=checker)
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"controller": controller})
    qml = Path(__file__).parents[2] / "src/macility/modules/lid_automation/View.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    try:
        root = engine.rootObjects()[0]
        card = root.findChild(QObject, "permissionsCard")
        warning = root.findChild(QObject, "permissionWarningIcon")
        automation = root.findChild(QObject, "automationPermissionRow")
        accessibility = root.findChild(QObject, "accessibilityPermissionRow")
        action = root.findChild(QObject, "automationPermissionAction")
        recheck = root.findChild(QObject, "recheckPermissionsAction")
        normal_color = card.property("color")
        assert not card.property("needsAttention")
        assert not any(item.property("visible") for item in (warning, automation, accessibility, recheck))
        checker.return_value = LockPermissions("Denied", True)
        controller.refreshPermissions()
        assert card.property("needsAttention")
        assert card.property("color") != normal_color
        assert warning.property("visible")
        assert automation.property("visible")
        assert action.property("text") == "Open Settings"
        assert not accessibility.property("visible")
        assert recheck.property("visible")
        checker.return_value = LockPermissions("Allowed", False)
        controller.refreshPermissions()
        assert not automation.property("visible")
        assert accessibility.property("visible")
        checker.return_value = LockPermissions("Allowed", True)
        controller.refreshPermissions()
        assert card.property("color") == normal_color
        assert not warning.property("visible")
        assert not recheck.property("visible")
    finally:
        delete(engine)


def test_monitoring_switch_disables_settings(qt_app, tmp_path):
    controller = LidController(tmp_path / "settings.json", Sensor)
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"controller": controller})
    qml = Path(__file__).parents[2] / "src/macility/modules/lid_automation/View.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    try:
        root = engine.rootObjects()[0]
        switch = root.findChild(QObject, "monitoringSwitch")
        cards = [root.findChild(QObject, name) for name in ("permissionsCard", "behaviorCard")]
        editors = [
            root.findChild(QObject, name)
            for name in ("thresholdEditor", "hysteresisEditor", "intervalEditor", "dryRunEditor")
        ]
        assert not switch.property("checked")
        assert not any(item.property("enabled") for item in cards + editors)
        assert switch.setProperty("checked", True)
        assert QMetaObject.invokeMethod(switch, "toggled")
        assert controller.running
        assert all(item.property("enabled") for item in cards + editors)
        assert root.findChild(QObject, "liveAngle").property("text") == "100°"
        assert switch.setProperty("checked", False)
        assert QMetaObject.invokeMethod(switch, "toggled")
        assert not controller.running
        assert not any(item.property("enabled") for item in cards + editors)
        controller.start()
        assert switch.property("checked")
        controller.stop()
        assert not switch.property("checked")
    finally:
        controller.shutdown()
        delete(engine)
