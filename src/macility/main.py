"""Macility desktop entry point."""
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication, QSystemTrayIcon
from shiboken6 import delete

from .core.diagnostics import LOGGER, Diagnostics
from .core.modules import ModuleRegistry, discover
from .core.settings import AppSettings
from .core.startup import LABEL, LoginStartup
from .core.tray import LOGO_PATH, MenuBar, show_window
from .core.updates import UpdateChecker


def application_version():
    project = Path(__file__).resolve().parents[2] / "pyproject.toml"
    if project.is_file():
        return tomllib.loads(project.read_text())["project"]["version"]
    return version("macility")


def login_command():
    if getattr(sys, "frozen", False):
        bundle = Path(sys.executable).resolve().parents[2]
        return ["/usr/bin/open", "-a", str(bundle), "--args", "--background"]
    bundle = Path(__file__).resolve().parents[2] / "dist/Macility.app"
    if bundle.is_dir():
        return ["/usr/bin/open", "-a", str(bundle), "--args", "--background"]
    return [sys.executable, "-m", "macility", "--background"]


def verify_views(window, registry):
    for page in ("catalogue", "settings", "diagnostics"):
        window.setProperty("page", page)
        if not window.property("contentReady"):
            LOGGER.error("Could not load %s", page)
            return 1
    for index, definition in enumerate(registry.definitions):
        registry.select(index)
        window.setProperty("page", "module")
        if not window.property("contentReady"):
            LOGGER.error("Could not load module %s", definition.identifier)
            return 1
    return 0


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Macility")
    app.setWindowIcon(QIcon(str(LOGO_PATH)))
    app.setApplicationVersion(application_version())
    config_dir = Path.home() / "Library/Application Support/Macility"
    diagnostics = Diagnostics(Path.home() / "Library/Logs/Macility")
    LOGGER.info("Macility %s started", app.applicationVersion())
    settings = AppSettings(config_dir / "application.json", app.styleHints())
    registry = ModuleRegistry(discover(), config_dir)
    startup = LoginStartup(Path.home() / f"Library/LaunchAgents/{LABEL}.plist", login_command())
    engine = QQmlApplicationEngine()
    context = engine.rootContext()
    context.setContextProperty("registry", registry)
    context.setContextProperty("startup", startup)
    context.setContextProperty("appSettings", settings)
    context.setContextProperty("diagnostics", diagnostics)
    context.setContextProperty("appVersion", app.applicationVersion())
    updates = UpdateChecker(app.applicationVersion())
    context.setContextProperty("updates", updates)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).parent / "ui/Main.qml")))
    if not engine.rootObjects():
        LOGGER.error("Could not load the application window")
        diagnostics.close()
        delete(engine)
        return 1
    window = engine.rootObjects()[0]
    if "--smoke-test" in sys.argv:
        result = verify_views(window, registry)
        delete(engine)
        diagnostics.close()
        return result
    tray_available = QSystemTrayIcon.isSystemTrayAvailable()
    window.setProperty("keepRunning", tray_available)
    app.setQuitOnLastWindowClosed(not tray_available)
    tray = MenuBar(app, window, registry) if tray_available else None
    registry.restore()
    if "--background" not in sys.argv or not tray_available:
        show_window(window)
    try:
        return app.exec()
    finally:
        if tray is not None:
            tray.tray.hide()
        registry.shutdown()
        delete(engine)
        LOGGER.info("Macility stopped")
        diagnostics.close()
