import json
import platform
from pathlib import Path
from unittest.mock import Mock

from PySide6.QtCore import QMetaObject, QObject, QProcess, QUrl
from PySide6.QtNetwork import QNetworkReply
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest
from shiboken6 import delete

from macility.core.diagnostics import Diagnostics
from macility.core.modules import ModuleRegistry, discover
from macility.core.settings import AppSettings
from macility.core.startup import LoginStartup
from macility.core.updates import UpdateChecker
from macility.main import verify_views
from macility.modules.system_monitor.metrics import Snapshot


def visual_child(item, name):
    if item.objectName() == name:
        return item
    for child in item.childItems():
        match = visual_child(child, name)
        if match is not None:
            return match
    return None


def test_window_and_login_setting(qt_app, tmp_path):
    registry = ModuleRegistry(discover(), tmp_path)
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
        assert visual_child(window.contentItem(), "activeTool-1") is None
        module = visual_child(window.contentItem(), "catalogueTool")
        assert QMetaObject.invokeMethod(module, "clicked")
        assert registry.selectedIndex == 1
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
        active = visual_child(window.contentItem(), "activeTool-1")
        assert active.property("text") == "System Monitor"
        assert QMetaObject.invokeMethod(window.findChild(QObject, "settingsNavigation"), "clicked")
        assert QMetaObject.invokeMethod(active, "clicked")
        QTest.qWait(20)
        assert registry.selectedIndex == 1
        monitoring = window.findChild(QObject, "systemMonitoring")
        assert monitoring.setProperty("checked", False)
        assert QMetaObject.invokeMethod(monitoring, "toggled")
        assert not monitor.running
        assert window.findChild(QObject, "activeToolsRepeater").property("count") == 0
        QTest.qWait(20)
        assert visual_child(window.contentItem(), "activeTool-1") is None
        assert window.property("page") == "module"
        assert window.findChild(QObject, "systemMonitoring") is not None
        window.openModule(0)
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
