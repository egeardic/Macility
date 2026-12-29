import json
import platform
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, patch

from PySide6.QtCore import QMetaObject, QObject, QPointF, QProcess, QUrl
from PySide6.QtNetwork import QNetworkReply
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from shiboken6 import delete

from macility.core.diagnostics import Diagnostics
from macility.core.modules import ModuleRegistry, discover
from macility.core.permissions import LockPermissions
from macility.core.settings import AppSettings
from macility.core.startup import LoginStartup
from macility.core.updates import UpdateChecker
from macility.main import verify_views
from macility.modules.battery_monitor.metrics import Battery
from macility.modules.network_monitor.metrics import Counters
from macility.modules.system_monitor.metrics import Snapshot


def visual_child(item, name):
    if item.objectName() == name:
        return item
    for child in item.childItems():
        match = visual_child(child, name)
        if match is not None:
            return match
    return None


def heading_position(window):
    icon = visual_child(window.contentItem(), "headingIcon")
    title = visual_child(window.contentItem(), "headingTitle")
    origin = icon.mapToScene(QPointF())
    label = title.mapToScene(QPointF())
    assert abs(origin.y() + icon.height() / 2 - label.y() - title.height() / 2) <= 1
    assert label.x() - origin.x() - icon.width() == 10
    return origin


def test_window_and_login_setting(tmp_path):
    # Match production: the full application window owns its Qt process for its lifetime.
    # Reusing the process after engine teardown can invalidate subsequent QML bindings.
    subprocess.run([sys.executable, str(Path(__file__).resolve()), str(tmp_path)], check=True)


def exercise_window(qt_app, tmp_path):
    definitions = discover()
    registry = ModuleRegistry(definitions, tmp_path)
    indices = {module.identifier: index for index, module in enumerate(definitions)}
    system_index = indices["system_monitor"]
    startup = LoginStartup(tmp_path / "login.plist", ["macility"])
    settings = AppSettings(tmp_path / "app.json", qt_app.styleHints())
    diagnostics = Diagnostics(tmp_path / "logs")
    updates = UpdateChecker("0.1.6")
    updates.manager = Mock()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("registry", registry)
    engine.rootContext().setContextProperty("startup", startup)
    engine.rootContext().setContextProperty("appVersion", "0.1.6")
    engine.rootContext().setContextProperty("appSettings", settings)
    engine.rootContext().setContextProperty("diagnostics", diagnostics)
    engine.rootContext().setContextProperty("updates", updates)
    qml = Path(__file__).parents[2] / "src/macility/ui/Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml)))
    try:
        window = engine.rootObjects()[0]
        assert window.property("page") == "catalogue"
        assert isinstance(window, QQuickWindow)
        assert window.findChild(QObject, "applicationLogo").property("ready")
        category = visual_child(window.contentItem(), "category-System")
        assert QMetaObject.invokeMethod(category, "clicked")
        assert window.property("category") == "System"
        assert visual_child(window.contentItem(), "activeTool-0") is None
        assert visual_child(window.contentItem(), f"activeTool-{system_index}") is None
        module = visual_child(window.contentItem(), "catalogueTool")
        assert QMetaObject.invokeMethod(module, "clicked")
        assert registry.selectedIndex == system_index
        monitoring = window.findChild(QObject, "systemMonitoring")
        assert monitoring is not None
        assert window.findChild(QObject, "cpuMetric").property("value") == -1
        assert window.findChild(QObject, "memoryMetric").property("value") == -1
        monitor = registry.controller
        metrics = Mock()
        metrics.sample.return_value = Snapshot(30, 75)
        monitor.metrics_factory = lambda: metrics
        monitor.gpu_process = Mock()
        monitor.gpu_process.state.return_value = QProcess.ProcessState.NotRunning
        assert monitoring.setProperty("checked", True)
        assert QMetaObject.invokeMethod(monitoring, "toggled")
        assert visual_child(window.contentItem(), "activeTool-0") is None
        active = visual_child(window.contentItem(), f"activeTool-{system_index}")
        assert active.property("text") == "System Monitor"
        assert QMetaObject.invokeMethod(window.findChild(QObject, "settingsNavigation"), "clicked")
        assert QMetaObject.invokeMethod(active, "clicked")
        QTest.qWait(20)
        assert registry.selectedIndex == system_index
        monitoring = window.findChild(QObject, "systemMonitoring")
        assert monitoring.setProperty("checked", False)
        assert QMetaObject.invokeMethod(monitoring, "toggled")
        assert not monitor.running
        assert window.findChild(QObject, "activeToolsRepeater").property("count") == 0
        QTest.qWait(20)
        assert visual_child(window.contentItem(), f"activeTool-{system_index}") is None
        assert window.property("page") == "module"
        assert window.findChild(QObject, "systemMonitoring") is not None
        heading = heading_position(window)
        window.openModule(0)
        assert heading_position(window) == heading
        battery = registry.controller
        battery.reader = Mock(return_value=Battery(36, "Discharging", "About 30 min remaining"))
        battery.energy.sample = Mock(return_value=([{"name": "Editor", "watts": 0.45}], "5 s"))
        battery.power.refresh = Mock()
        battery.power.toggle = Mock()
        battery.power.mode = False
        battery.power.changed.emit()
        switch = window.findChild(QObject, "batteryMonitoring")
        charge = window.findChild(QObject, "batteryPercent")
        assert charge.property("text") == "—"
        assert switch.setProperty("checked", True)
        assert QMetaObject.invokeMethod(switch, "toggled")
        assert charge.property("text") == "36%"
        rows = window.findChild(QObject, "appEnergyRows")
        assert rows.property("count") == 1
        assert window.findChild(QObject, "powerStatus").property("text") == "On battery · Off"
        toggle = window.findChild(QObject, "powerToggle")
        card = visual_child(window.contentItem(), "powerCard")
        settings_button = visual_child(card, "batterySettings")
        window.show()
        assert QTest.qWaitForWindowExposed(window)
        button_right = settings_button.mapToItem(card, QPointF()).x() + settings_button.width()
        switch_left = toggle.mapToItem(card, QPointF()).x()
        assert button_right <= switch_left
        assert card.width() - switch_left - toggle.width() == 22
        assert not toggle.property("checked")
        assert QMetaObject.invokeMethod(toggle, "click")
        battery.power.toggle.assert_called_once()
        battery.power.changed.emit()
        assert not toggle.property("checked")
        battery.power.mode = True
        battery.power.changed.emit()
        assert toggle.property("checked")
        fill = window.findChild(QObject, "chargeFill")
        assert fill.property("color").name() == "#23b260"
        assert visual_child(window.contentItem(), "energyFill").property("color").name() == "#23b260"
        battery.reader.return_value = Battery(20, "Discharging", "About 30 min remaining")
        battery.energy.sample.return_value = ([{"name": "Editor", "watts": 1.0}], "30 s")
        battery.poll()
        assert fill.property("color").name() == "#e24949"
        assert visual_child(window.contentItem(), "energyFill").property("color").name() == "#e24949"
        estimate = window.findChild(QObject, "batteryEstimate")
        assert estimate.property("text") == "About 30 min remaining"
        assert visual_child(window.contentItem(), "activeTool-0").property("text") == "Battery Monitor"
        assert switch.setProperty("checked", False)
        assert QMetaObject.invokeMethod(switch, "toggled")
        assert charge.property("text") == "—"
        assert not battery.running
        window.openModule(indices["network_monitor"])
        assert heading_position(window) == heading
        network = registry.controller
        network.reader = Mock(side_effect=[
            Counters("en0", "Wi-Fi", 200, 100),
            Counters("en0", "Wi-Fi", 4200, 600),
            Counters("en0", "Wi-Fi", 6200, 800),
        ])
        network.clock = Mock(side_effect=[0, 2, 4])
        toggle = window.findChild(QObject, "networkMonitoring")
        assert QMetaObject.invokeMethod(toggle, "click")
        assert network.running
        assert window.findChild(QObject, "networkConnection").property("text") == "Wi-Fi · en0"
        network.poll()
        network.poll()
        assert window.findChild(QObject, "downloadRate").property("reading") == "1.0 kB/s"
        assert window.findChild(QObject, "uploadRate").property("reading") == "100 B/s"
        assert window.findChild(QObject, "networkChart").property("maximum") == 2000
        assert QMetaObject.invokeMethod(toggle, "click")
        assert not network.running
        window.openModule(1)
        assert heading_position(window) == heading
        assert window.findChild(QObject, "thresholdEditor") is not None
        assert QMetaObject.invokeMethod(window.findChild(QObject, "settingsNavigation"), "clicked")
        assert window.findChild(QObject, "appearanceEditor") is not None
        check = window.findChild(QObject, "checkForUpdates")
        last_check = window.findChild(QObject, "lastUpdateCheck")
        assert last_check.property("text") == "Never checked"
        assert check.property("enabled")
        assert QMetaObject.invokeMethod(check, "clicked")
        assert not check.property("enabled")
        updates.manager.get.assert_called_once()
        assert window.findChild(QObject, "updateStatus").property("text") == updates.status
        reply = Mock()
        reply.attribute.return_value = 200
        reply.error.return_value = QNetworkReply.NetworkError.NoError
        reply.readAll.return_value = json.dumps({
            "tag_name": "v0.1.7", "body": "Local release notes",
            "assets": [{"name": f"Macility-0.1.7-{platform.machine()}.zip", "size": 1048576}],
        }).encode()
        updates.finish(reply)
        assert check.property("enabled")
        assert last_check.property("text").startswith("Last checked · ")
        assert window.findChild(QObject, "updateStatus").property("text") == (
            "Macility 0.1.7 is available."
        )
        window.show()
        assert window.findChild(QObject, "downloadUpdate").property("visible")
        assert window.findChild(QObject, "updateDownloadSize").property("text") == "Download size: 1.0 MB"
        assert not window.findChild(QObject, "updateDownloadProgress").property("visible")
        login = window.findChild(QObject, "loginStartup")
        assert login is not None
        startup.setEnabled(True)
        assert login.property("checked")
        startup.setEnabled(False)
        assert not login.property("checked")
        assert QMetaObject.invokeMethod(window.findChild(QObject, "diagnosticsNavigation"), "clicked")
        assert window.findChild(QObject, "diagnosticLog") is not None
        assert verify_views(window, registry) == 0
        window.setProperty("keepRunning", True)
        window.show()
        window.close()
        assert not window.isVisible()
        assert not registry.controller.running
    finally:
        registry.shutdown()
        delete(engine)
        diagnostics.close()


if __name__ == "__main__":
    with patch("macility.modules.lid_automation.controller.check_lock_permissions",
               return_value=LockPermissions("Allowed", True)):
        exercise_window(QApplication([]), Path(sys.argv[1]))
