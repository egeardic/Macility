"""Configure optional macOS login startup via a user LaunchAgent."""
import plistlib
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

LABEL = "com.macility.login"


class LoginStartup(QObject):
    changed = Signal()

    def __init__(self, path: Path, command: list[str]):
        super().__init__()
        self.path = path
        self.command = command
        self.message = ""

    @Property(bool, notify=changed)
    def enabled(self):
        return self.path.is_file()

    @Property(str, notify=changed)
    def status(self):
        return self.message

    @Slot(bool)
    def setEnabled(self, enabled):
        try:
            if enabled:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                temporary = self.path.with_suffix(".tmp")
                temporary.write_bytes(plistlib.dumps({
                    "Label": LABEL,
                    "ProgramArguments": self.command,
                    "RunAtLoad": True,
                    "LimitLoadToSessionType": "Aqua",
                }))
                temporary.replace(self.path)
            else:
                self.path.unlink(missing_ok=True)
        except OSError as error:
            self.message = f"Could not change login startup: {error}"
        else:
            self.message = "Login startup enabled" if enabled else "Login startup disabled"
        self.changed.emit()
