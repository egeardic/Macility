"""Native system tray menu and window lifecycle."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .native_status import NativeStatusItem

LOGO_PATH = Path(__file__).resolve().parents[1] / "assets/logo.png"


def tray_icon():
    pixmap = QPixmap(str(LOGO_PATH)).scaled(
        36, 36, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
    )
    pixmap.setDevicePixelRatio(2)
    return QIcon(pixmap)


def metric_icon(text):
    font = QFont()
    font.setPixelSize(12)
    width = QFontMetrics(font).horizontalAdvance(text) + 8
    pixmap = QPixmap(width * 2, 36)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setFont(font)
    painter.setPen(QColor("black"))
    painter.drawText(0, 0, width, 18, Qt.AlignmentFlag.AlignCenter, text)
    painter.end()
    icon = QIcon(pixmap)
    icon.setIsMask(True)
    return icon


class QtStatusItem(QSystemTrayIcon):
    def __init__(self, app, menu, activate):
        super().__init__(tray_icon(), app)
        self.setToolTip("Macility")
        self.setContextMenu(menu)
        self.activated.connect(activate)
        self.show()

    def setMetrics(self, text):
        self.setIcon(metric_icon(text) if text else tray_icon())
        self.setToolTip(text or "Macility")


def show_window(window):
    window.show()
    window.raise_()
    window.requestActivate()


def sync_module_action(action, controller):
    action.setChecked(controller.running)
    action.setVisible(controller.running)


class MenuBar:
    def __init__(self, app, window, registry):
        self.controllers = registry.controllers
        self.metric_text = ""
        self.menu = QMenu()
        self.menu.addAction("Open Macility", lambda: show_window(window))
        active_separator = self.menu.addSeparator()
        active_separator.setVisible(bool(registry.activeTools))
        registry.activeToolsChanged.connect(
            lambda: active_separator.setVisible(bool(registry.activeTools))
        )
        for definition, controller in zip(registry.definitions, registry.controllers):
            action = self.menu.addAction(definition.name)
            action.setCheckable(True)
            sync_module_action(action, controller)
            action.triggered.connect(
                lambda checked, module=controller: module.start() if checked else module.stop()
            )
            controller.changed.connect(
                lambda item=action, module=controller: sync_module_action(item, module)
            )
            controller.changed.connect(self.refresh_metrics)
        self.menu.addSeparator()
        self.menu.addAction("Quit Macility", app.quit)
        self.window = window
        if QApplication.platformName() == "cocoa":
            self.tray = NativeStatusItem(self.menu, LOGO_PATH)
        else:
            self.tray = QtStatusItem(app, self.menu, self.activate)

    def refresh_metrics(self):
        text = "  ".join(filter(None, (getattr(controller, "menuBarText", "")
                                       for controller in self.controllers)))
        if text != self.metric_text:
            self.metric_text = text
            self.tray.setMetrics(text)

    def activate(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            show_window(self.window)
