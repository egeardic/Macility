"""Independent lifecycle and read-only metrics for System Monitor."""
import json
from collections import deque

import psutil
from PySide6.QtCore import Property, QObject, QProcess, QTimer, Signal, Slot

from macility.core.settings import write_json

from .metrics import Snapshot, SystemMetrics, gpu_description

INTERVALS = (1, 2, 5, 10)
MENU_METRICS = ("Off", "CPU", "Memory", "GPU", "Temperature", "All")
CARDS = ("CPU", "Memory", "GPU", "Temperature")


class SystemMonitorController(QObject):
    changed = Signal()
    cardsChanged = Signal()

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
        self.menu_metric = "Off"
        self.cards = list(CARDS)
        self.card_order = list(CARDS)
        self.history = deque(maxlen=60)
        try:
            if path.exists():
                settings = json.loads(path.read_text())
                enabled = settings["enabled"]
                seconds = settings["interval"]
                if type(enabled) is not bool or type(seconds) is not int or seconds not in INTERVALS:
                    raise ValueError("Invalid monitor settings")
                menu_metric = settings.get("menu_metric", "Off")
                cards = settings.get("cards", list(CARDS))
                card_order = settings.get("card_order", list(CARDS))
                if menu_metric not in MENU_METRICS or not isinstance(cards, list) or any(
                    card not in CARDS for card in cards
                ):
                    raise ValueError("Invalid display settings")
                if not isinstance(card_order, list) or sorted(card_order) != sorted(CARDS):
                    raise ValueError("Invalid card order")
                self.enabled, self.seconds = enabled, seconds
                self.menu_metric, self.cards = menu_metric, cards
                self.card_order = card_order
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

    @Property("QVariantMap", notify=changed)
    def details(self):
        sample = self.snapshot
        return {
            "perCore": list(sample.per_core), "available": sample.available_gib,
            "wired": sample.wired_gib, "active": sample.active_gib,
            "inactive": sample.inactive_gib, "swapUsed": sample.swap_used,
            "swapTotal": sample.swap_total, "pressure": sample.pressure,
            "gpuUsage": sample.gpu, "gpuUsed": sample.gpu_used_gib,
            "gpuAllocated": sample.gpu_allocated_gib, "cpuTemperature": sample.cpu_temperature,
            "gpuTemperature": sample.gpu_temperature,
        }

    @Property("QVariantList", notify=changed)
    def samples(self):
        return list(self.history)

    @Property(str, notify=changed)
    def menuMetric(self):
        return self.menu_metric

    @Property("QStringList", notify=cardsChanged)
    def visibleCards(self):
        return [card for card in self.card_order if card in self.cards]

    @Property(str, notify=changed)
    def menuBarText(self):
        if not self.running or self.menu_metric == "Off":
            return ""
        sample = self.snapshot
        metrics = {
            "CPU": [("CPU", sample.cpu, "%")], "Memory": [("RAM", sample.memory, "%")],
            "GPU": [("GPU", sample.gpu, "%")],
            "Temperature": [("CPU", sample.cpu_temperature, "°C"),
                            ("GPU", sample.gpu_temperature, "°C")],
        }
        selected = (
            [metric for group in metrics.values() for metric in group]
            if self.menu_metric == "All" else metrics[self.menu_metric]
        )
        return "  ".join(f"{label} {value:.0f}{unit}" if value >= 0 else f"{label} —"
                         for label, value, unit in selected)

    @Slot(str)
    def setMenuMetric(self, metric):
        if metric in MENU_METRICS and metric != self.menu_metric:
            previous = self.menu_metric
            self.menu_metric = metric
            if not self.save(self.enabled, self.seconds):
                self.menu_metric = previous
            self.changed.emit()

    @Slot(str, bool)
    def setCardVisible(self, card, visible):
        if card in CARDS and (card in self.cards) != visible:
            previous = self.cards
            self.cards = [item for item in CARDS if (item == card and visible) or
                          (item != card and item in previous)]
            if not self.save(self.enabled, self.seconds):
                self.cards = previous
            self.cardsChanged.emit()
            self.changed.emit()

    @Slot(str, str)
    def moveCard(self, source, target):
        visible = self.visibleCards
        if source not in visible or target not in visible or source == target:
            return
        previous = self.card_order
        target_index = visible.index(target)
        visible.remove(source)
        visible.insert(target_index, source)
        reordered = iter(visible)
        self.card_order = [next(reordered) if card in visible else card for card in previous]
        if not self.save(self.enabled, self.seconds):
            self.card_order = previous
        self.cardsChanged.emit()
        self.changed.emit()

    def save(self, enabled, seconds):
        try:
            write_json(self.path, {"enabled": enabled, "interval": seconds,
                                   "menu_metric": self.menu_metric, "cards": self.cards,
                                   "card_order": self.card_order})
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
                self.history.clear()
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
        if self.metrics is not None:
            self.metrics.close()
        self.metrics = None
        self.history.clear()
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
        sample = self.snapshot
        self.history.append({"cpu": sample.cpu, "memory": sample.memory, "gpu": sample.gpu,
                             "cpuTemperature": sample.cpu_temperature,
                             "gpuTemperature": sample.gpu_temperature})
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
