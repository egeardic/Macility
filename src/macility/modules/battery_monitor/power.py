"""Read and change only the battery profile using macOS authorization."""
from PySide6.QtCore import Property, QObject, QProcess, Signal, Slot


def battery_mode(output):
    in_battery = False
    for line in output.splitlines():
        if line.endswith(":"):
            in_battery = line.strip() == "Battery Power:"
        elif in_battery and line.split() in (["lowpowermode", "0"], ["lowpowermode", "1"]):
            return line.strip().endswith("1")
    return None


class PowerMode(QObject):
    changed = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.process = QProcess(self)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.failed)
        self.mode = None
        self.pending = None
        self.message = ""

    @Property(str, notify=changed)
    def status(self):
        if self.mode is None:
            return "Unavailable"
        return "On" if self.mode else "Off"

    @Property(str, notify=changed)
    def notice(self):
        return self.message

    @Property(bool, notify=changed)
    def busy(self):
        return self.process.state() != QProcess.ProcessState.NotRunning

    def refresh(self):
        if not self.busy:
            self.process.start("/usr/bin/pmset", ["-g", "custom"])
            self.changed.emit()

    @Slot()
    def toggle(self):
        if self.busy or self.mode is None or not self.parent().running:
            return
        self.pending = not self.mode
        self.message = "Waiting for macOS approval…"
        command = f"/usr/bin/pmset -b lowpowermode {int(self.pending)}"
        self.process.start("/usr/bin/osascript", [
            "-e", f'do shell script "{command}" with administrator privileges',
        ])
        self.changed.emit()

    def finished(self, code, status):
        if not self.parent().running:
            return
        success = code == 0 and status == QProcess.ExitStatus.NormalExit
        if self.process.program() == "/usr/bin/osascript":
            if not success:
                self.message = "Change cancelled or denied. Check Battery settings."
                self.pending = None
            self.refresh()
            return
        output = bytes(self.process.readAllStandardOutput()).decode(errors="replace")
        self.mode = battery_mode(output) if success else None
        if self.pending is not None:
            self.message = "" if self.mode == self.pending else "Could not verify the change."
            self.pending = None
        self.changed.emit()

    def failed(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.mode = None
            self.pending = None
            self.message = "Could not open the macOS power controls."
            self.changed.emit()

    def shutdown(self):
        if self.busy:
            self.process.kill()
            self.process.waitForFinished(1000)
        self.mode = None
        self.pending = None
        self.message = ""
        self.changed.emit()
