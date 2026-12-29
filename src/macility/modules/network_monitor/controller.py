"""Sample the primary connection only while monitoring is enabled."""
import json
from collections import deque
from time import monotonic

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from macility.core.settings import write_json

from .metrics import read_counters


def format_rate(rate):
    for scale, unit in ((1e9, "GB"), (1e6, "MB"), (1e3, "kB")):
        if rate >= scale:
            return f"{rate / scale:.1f} {unit}/s"
    return f"{rate:.0f} B/s"


class NetworkMonitorController(QObject):
    changed = Signal()

    def __init__(self, path, reader=read_counters, clock=monotonic):
        super().__init__()
        self.path = path
        self.reader = reader
        self.clock = clock
        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self.poll)
        self.history = deque(maxlen=60)
        self.reset("Monitoring stopped")
        self.enabled = False
        try:
            if path.exists():
                enabled = json.loads(path.read_text())["enabled"]
                if type(enabled) is not bool:
                    raise ValueError("Invalid network settings")
                self.enabled = enabled
        except (OSError, ValueError, KeyError, TypeError):
            self.message = "Could not load network settings"

    @Property(bool, notify=changed)
    def running(self):
        return self.timer.isActive()

    @Property(str, notify=changed)
    def connection(self):
        return self.message

    @Property(bool, notify=changed)
    def connected(self):
        return self.previous is not None

    @Property(str, notify=changed)
    def download(self):
        return format_rate(self.history[-1]["download"]) if self.history else "—"

    @Property(str, notify=changed)
    def upload(self):
        return format_rate(self.history[-1]["upload"]) if self.history else "—"

    @Property("QVariantList", notify=changed)
    def samples(self):
        return list(self.history)

    @Property(float, notify=changed)
    def peak(self):
        return max((max(sample.values()) for sample in self.history), default=0)

    @Property(str, notify=changed)
    def peakLabel(self):
        return format_rate(self.peak) if self.history else "—"

    def restore(self):
        if self.enabled and not self.running:
            self.timer.start()
            self.poll()

    @Slot()
    def start(self):
        if self.running:
            return
        try:
            write_json(self.path, {"enabled": True})
        except OSError:
            self.message = "Could not save network settings"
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
            self.message = "Monitoring stopped. Could not save this preference."
            self.changed.emit()

    def shutdown(self):
        self.timer.stop()
        self.reset("Monitoring stopped")
        self.changed.emit()

    def poll(self):
        if not self.running:
            return
        try:
            current = self.reader()
        except (OSError, KeyError, ValueError):
            self.reset("Network statistics unavailable")
        else:
            if current is None:
                self.reset("No active connection")
            else:
                self.record(current, self.clock())
        self.changed.emit()

    def reset(self, message):
        self.previous = None
        self.history.clear()
        self.message = message

    def record(self, current, now):
        self.message = current.name
        if current.name != current.interface:
            self.message += f" · {current.interface}"
        baseline = self.previous
        self.previous = current, now
        if baseline is None:
            return
        previous, timestamp = baseline
        elapsed = now - timestamp
        received = current.received - previous.received
        sent = current.sent - previous.sent
        # Ignore interface changes, counter resets and long gaps such as sleep.
        if (
            current.interface != previous.interface
            or received < 0
            or sent < 0
            or not 0 < elapsed <= 5
        ):
            self.history.clear()
            return
        self.history.append({"download": received / elapsed, "upload": sent / elapsed})
