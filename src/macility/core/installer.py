"""Stage a release and hand replacement off to a process outside the app bundle."""
import os
import plistlib
import shutil
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QObject, QProcess, QTimer, Signal

PREPARE = '''set -eu
/usr/bin/curl --silent --show-error --fail --location --proto '=https' --proto-redir '=https' \
    --connect-timeout 30 --max-time 900 --output "$2/release.zip" "$1"
/usr/bin/ditto -x -k "$2/release.zip" "$2"
/usr/bin/codesign --verify --deep --strict "$2/Macility.app"
'''

REPLACE = '''set -eu
cd /
while kill -0 "$1" 2>/dev/null; do sleep 1; done
if ! mv "$2" "$3/previous.app"; then
    /usr/bin/open "$2"
    /usr/bin/osascript -e 'display alert "Macility update failed" message "The previous version is still installed."'
    exit 1
fi
if mv "$3/Macility.app" "$2" && /usr/bin/open "$2"; then
    rm -rf "$3"
else
    if [ -e "$2" ]; then mv "$2" "$3/failed.app"; fi
    mv "$3/previous.app" "$2"
    /usr/bin/open "$2"
    /usr/bin/osascript -e 'display alert "Macility update failed" message "The previous version was restored."'
    exit 1
fi
'''


def installed_bundle():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parents[2]
    return None


class ReleaseInstaller(QObject):
    finished = Signal(str)
    downloaded = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bundle = installed_bundle()
        self.process = QProcess(self)
        self.process.finished.connect(self.prepared)
        self.process.errorOccurred.connect(self.process_error)
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.report_progress)
        self.stage = None
        self.version = ""

    def start(self, url, version):
        self.version = version
        try:
            self.stage = Path(tempfile.mkdtemp(prefix=".macility-update-", dir=self.bundle.parent))
        except OSError as error:
            self.fail(str(error))
            return
        self.timer.start()
        self.process.start("/bin/sh", ["-c", PREPARE, "macility-update", url, str(self.stage)])

    def report_progress(self):
        try:
            size = (self.stage / "release.zip").stat().st_size
        except OSError:
            return
        self.downloaded.emit(float(size))

    def fail(self, message):
        self.timer.stop()
        if self.stage is not None:
            shutil.rmtree(self.stage, ignore_errors=True)
            self.stage = None
        self.finished.emit(f"Could not install update: {message}")

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.fail(self.process.errorString())

    def prepared(self, exit_code, exit_status):
        self.timer.stop()
        if exit_code != 0 or exit_status != QProcess.ExitStatus.NormalExit:
            self.fail(bytes(self.process.readAllStandardError()).decode(errors="replace").strip())
            return
        try:
            info = plistlib.loads((self.stage / "Macility.app/Contents/Info.plist").read_bytes())
            if (info.get("CFBundleIdentifier"), info.get("CFBundleShortVersionString")) != (
                "com.macility.app", self.version
            ):
                raise ValueError("Release bundle identity or version does not match")
            started, _ = QProcess.startDetached("/bin/sh", [
                "-c", REPLACE, "macility-update", str(os.getpid()), str(self.bundle), str(self.stage)
            ], "/")
            if not started:
                raise OSError("Could not start the replacement process")
        except (OSError, ValueError, plistlib.InvalidFileException) as error:
            self.fail(str(error))
            return
        QCoreApplication.quit()
