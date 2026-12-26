"""Independent battery sampling and saved monitoring preference."""
import json

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from macility.core.settings import write_json

from .energy import AppEnergy
from .metrics import Battery, read_battery
from .power import PowerMode


class BatteryMonitorController(QObject):
    changed = Signal()
    appsChanged = Signal()

    def __init__(self, path, reader=read_battery):
        super().__init__()
        self.path = path
        self.reader = reader
        self.timer = QTimer(self)
        self.timer.setInterval(30_000)
        self.timer.timeout.connect(self.poll)
        self.power = PowerMode(self)
        self.power.changed.connect(self.changed)
        self.energy = AppEnergy()
        self.apps = []
        self.summary = ""
        self.first_sample = QTimer(self)
        self.first_sample.setSingleShot(True)
        self.first_sample.timeout.connect(self.refresh_apps)
        self.enabled = False
        self.sample = Battery(-1, "Monitoring stopped")
        try:
            if path.exists():
                enabled = json.loads(path.read_text())["enabled"]
                if type(enabled) is not bool:
                    raise ValueError("Invalid battery settings")
                self.enabled = enabled
        except (OSError, ValueError, KeyError, TypeError):
            self.sample = Battery(-1, "Could not load battery settings")

    @Property(bool, notify=changed)
    def running(self):
        return self.timer.isActive()

    @Property(int, notify=changed)
    def percent(self):
        return self.sample.percent

    @Property(str, notify=changed)
    def status(self):
        return self.sample.state

    @Property(str, notify=changed)
    def estimate(self):
        return self.sample.estimate

    @Property(QObject, constant=True)
    def powerMode(self):
        return self.power

    @Property("QVariantList", notify=appsChanged)
    def topApps(self):
        return self.apps

    @Property(str, notify=changed)
    def energySummary(self):
        return self.summary

    @Property("QStringList", notify=changed)
    def suggestions(self):
        tips = []
        if self.power.mode is False:
            tips.append("Enable Low Power Mode to reduce energy use on battery.")
        if self.apps and self.apps[0]["watts"] >= 0.1:
            name = self.apps[0]["name"]
            tips.append(f"{name} used the most power in this sample. Pause heavy tasks "
                        "or quit the app if you’re finished with it.")
        if 0 <= self.percent <= 20:
            tips.append("Charge is low. Save your work and pause large downloads.")
        tips.append("Dim the display and shorten the screen timeout in Lock Screen settings.")
        return tips

    def restore(self):
        if self.enabled and not self.running:
            self.timer.start()
            self.first_sample.start(5000)
            self.poll()

    @Slot()
    def start(self):
        if self.running:
            return
        try:
            write_json(self.path, {"enabled": True})
        except OSError:
            self.sample = Battery(-1, "Could not save battery settings")
            self.changed.emit()
            return
        self.enabled = True
        self.restore()

    @Slot()
    def stop(self):
        self.enabled = False
        self.shutdown()
        try:
            write_json(self.path, {"enabled": False})
        except OSError:
            self.sample = Battery(-1, "Monitoring stopped. Could not save this preference.")
            self.changed.emit()

    def shutdown(self):
        self.timer.stop()
        self.first_sample.stop()
        self.energy = AppEnergy()
        self.apps = []
        self.summary = ""
        self.appsChanged.emit()
        self.power.shutdown()
        self.sample = Battery(-1, "Monitoring stopped")
        self.changed.emit()

    def poll(self):
        if not self.running:
            return
        try:
            self.sample = self.reader() or Battery(-1, "No internal battery detected")
        except (OSError, ValueError, TypeError, KeyError):
            self.sample = Battery(-1, "Battery information unavailable")
        self.power.refresh()
        self.refresh_apps()

    def refresh_apps(self):
        self.apps, self.summary = self.energy.sample()
        self.appsChanged.emit()
        self.changed.emit()
