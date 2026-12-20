"""Bounded local diagnostic logging and a read-only log viewer."""
import logging
from logging.handlers import RotatingFileHandler

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

LOGGER = logging.getLogger("macility")


class Diagnostics(QObject):
    changed = Signal()

    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.path = directory / "macility.log"
        self.handler = None
        self.contents = ""
        try:
            directory.mkdir(parents=True, exist_ok=True)
            self.handler = RotatingFileHandler(
                self.path, maxBytes=512 * 1024, backupCount=2, encoding="utf-8"
            )
            self.handler.setFormatter(logging.Formatter(
                "%(asctime)s %(levelname)s %(name)s: %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            ))
            LOGGER.setLevel(logging.INFO)
            LOGGER.addHandler(self.handler)
        except OSError as error:
            self.contents = f"Log unavailable: {error}"

    @Property(str, notify=changed)
    def text(self):
        return self.contents

    @Property(str, constant=True)
    def location(self):
        return str(self.directory)

    @Slot()
    def refresh(self):
        try:
            self.contents = self.path.read_text(errors="replace") or "No diagnostic events yet."
        except OSError as error:
            self.contents = f"Log unavailable: {error}"
        self.changed.emit()

    @Slot()
    def openFolder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.directory)))

    def close(self):
        if self.handler is not None:
            LOGGER.removeHandler(self.handler)
            self.handler.close()
            self.handler = None
