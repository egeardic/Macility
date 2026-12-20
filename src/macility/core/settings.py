"""Shared JSON persistence and application appearance preferences."""
import json
from pathlib import Path

from PySide6.QtCore import Property, QObject, Qt, Signal, Slot

APPEARANCES = {
    "System": Qt.ColorScheme.Unknown,
    "Light": Qt.ColorScheme.Light,
    "Dark": Qt.ColorScheme.Dark,
}


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n")
    temporary.replace(path)


class AppSettings(QObject):
    changed = Signal()

    def __init__(self, path, style_hints):
        super().__init__()
        self.path = path
        self.style_hints = style_hints
        self.current = "System"
        self.message = ""
        try:
            if path.exists():
                appearance = json.loads(path.read_text())["appearance"]
                if appearance not in APPEARANCES:
                    raise ValueError("Unknown appearance")
                self.current = appearance
        except (OSError, ValueError, TypeError, KeyError):
            self.message = "Could not load appearance. Following system appearance."
        self.style_hints.setColorScheme(APPEARANCES[self.current])

    @Property(str, notify=changed)
    def appearance(self):
        return self.current

    @Property(str, notify=changed)
    def status(self):
        return self.message

    @Slot(str)
    def setAppearance(self, appearance):
        if appearance not in APPEARANCES or appearance == self.current:
            return
        try:
            write_json(self.path, {"appearance": appearance})
        except OSError as error:
            self.message = f"Could not save appearance: {error}"
        else:
            self.current = appearance
            self.style_hints.setColorScheme(APPEARANCES[appearance])
            self.message = ""
        self.changed.emit()
