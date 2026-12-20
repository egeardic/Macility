"""Native system tray menu and window lifecycle."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

LOGO_PATH = Path(__file__).resolve().parents[1] / "assets/logo.png"


def tray_icon():
    pixmap = QPixmap(str(LOGO_PATH)).scaled(
        36, 36, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
    )
    pixmap.setDevicePixelRatio(2)
    return QIcon(pixmap)


def show_window(window):
    window.show()
    window.raise_()
    window.requestActivate()


class MenuBar:
    def __init__(self, app, window, registry):
        self.tray = QSystemTrayIcon(tray_icon(), app)
        self.tray.setToolTip("Macility")
        self.menu = QMenu()
        self.menu.addAction("Open Macility", lambda: show_window(window))
        self.menu.addSeparator()
        for definition, controller in zip(registry.definitions, registry.controllers):
            action = self.menu.addAction(definition.name)
            action.setCheckable(True)
            action.setChecked(controller.running)
            action.triggered.connect(
                lambda checked, module=controller: module.start() if checked else module.stop()
            )
            controller.changed.connect(
                lambda item=action, module=controller: item.setChecked(module.running)
            )
        self.menu.addSeparator()
        self.menu.addAction("Quit Macility", app.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.activate)
        self.window = window
        self.tray.show()

    def activate(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            show_window(self.window)
