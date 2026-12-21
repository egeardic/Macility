"""Independent lifecycle and read-only metrics for System Monitor."""
import json

import psutil
from PySide6.QtCore import Property, QObject, QProcess, QTimer, Signal, Slot

from macility.core.settings import write_json

from .metrics import Snapshot, SystemMetrics, gpu_description

INTERVALS = (1, 2, 5, 10)


class SystemMonitorController(QObject):
    changed = Signal()

    def __init__(self, path, metrics_factory=SystemMetrics):
        super().__init__()
        self.path = path
        self.metrics_factory = metrics_factory
        self.metrics = None
        self.snapshot = Snapshot()
        self.enabled = False
        self.seconds = 2
        self.message = "Monitoring stopped"
        self.gpu = "—"
        try:
            if path.exists():
                settings = json.loads(path.read_text())
                enabled = settings["enabled"]
                seconds = settings["interval"]
                if type(enabled) is not bool or type(seconds) is not int or seconds not in INTERVALS:
                    raise ValueError("Invalid monitor settings")
                self.enabled, self.seconds = enabled, seconds
        except (OSError, ValueError, TypeError, KeyError) as error:
            self.message = f"Could not load settings: {error}"
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.gpu_process = QProcess(self)
        self.gpu_process.finished.connect(self.gpu_finished)
        self.gpu_process.errorOccurred.connect(self.gpu_error)

    @Property(bool, notify=changed)
    def running(self):
        return self.timer.isActive()

    @Property(int, notify=changed)
    def interval(self):
        return self.seconds

    @Property(float, notify=changed)
    def cpu(self):
        return self.snapshot.cpu

    @Property(float, notify=changed)
    def memory(self):
        return self.snapshot.memory

    @Property(float, notify=changed)
    def usedMemory(self):
        return self.snapshot.used_gib

    @Property(float, notify=changed)
    def totalMemory(self):
        return self.snapshot.total_gib

    @Property(int, notify=changed)
    def cpuCores(self):
        return self.snapshot.cores

    @Property(str, notify=changed)
    def gpuInfo(self):
        return self.gpu

    @Property(str, notify=changed)
    def status(self):
        return self.message

    def save(self, enabled, seconds):
        try:
            write_json(self.path, {"enabled": enabled, "interval": seconds})
        except OSError as error:
            self.message = f"Could not save settings: {error}"
            self.changed.emit()
            return False
        self.enabled, self.seconds = enabled, seconds
        return True

    @Slot(int)
    def setInterval(self, seconds):
        if seconds in INTERVALS and seconds != self.seconds and self.save(self.enabled, seconds):
            if self.running:
                self.timer.setInterval(seconds * 1000)
            self.changed.emit()

    @Slot()
    def start(self):
        if not self.running and self.save(True, self.seconds):
            self.restore()

    @Slot()
    def stop(self):
        saved = self.save(False, self.seconds)
        self.enabled = False
        self.shutdown()
        if not saved:
            self.message = "Monitoring stopped. Could not save the disabled preference."
            self.changed.emit()

    def restore(self):
        if self.enabled and not self.running:
            self.metrics = self.metrics_factory()
            self.timer.start(self.seconds * 1000)
            self.gpu = "Reading GPU information…"
            self.gpu_process.start(
                "/usr/sbin/system_profiler", ["SPDisplaysDataType", "-json", "-detailLevel", "mini"]
            )
            self.poll()

    def shutdown(self):
        self.timer.stop()
        if self.gpu_process.state() != QProcess.ProcessState.NotRunning:
            self.gpu_process.kill()
            self.gpu_process.waitForFinished(1000)
        self.metrics = None
        self.snapshot = Snapshot()
        self.gpu = "—"
        self.message = "Monitoring stopped"
        self.changed.emit()

    def poll(self):
        if not self.running:
            return
        try:
            self.snapshot = self.metrics.sample()
            self.message = "Monitoring active"
        except (OSError, psutil.Error) as error:
            self.snapshot = Snapshot()
            self.message = f"Metrics unavailable: {error}"
        self.changed.emit()

    def gpu_finished(self, code, status):
        if not self.running:
            return
        try:
            if code or status != QProcess.ExitStatus.NormalExit:
                raise ValueError("GPU query failed")
            self.gpu = gpu_description(bytes(self.gpu_process.readAllStandardOutput()))
        except (ValueError, TypeError, KeyError, AttributeError):
            self.gpu = "GPU information unavailable"
        self.changed.emit()

    def gpu_error(self, _error):
        if self.running:
            self.gpu = "GPU information unavailable"
            self.changed.emit()
