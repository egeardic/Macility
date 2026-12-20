"""On-demand checks for published Macility releases."""
import json
import platform
import re

from PySide6.QtCore import Property, QDateTime, QLocale, QObject, QUrl, Signal, Slot
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from .installer import ReleaseInstaller

REPOSITORY = "egeardic/Macility"
RELEASE_API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
RELEASE_URL = f"https://github.com/{REPOSITORY}/releases"


def version_parts(value):
    if not isinstance(value, str) or not re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+", value):
        raise ValueError("Expected a three-part release version")
    return tuple(map(int, value.removeprefix("v").split(".")))


class UpdateChecker(QObject):
    changed = Signal()

    def __init__(self, current_version):
        super().__init__()
        self.current_version = version_parts(current_version)
        self.manager = QNetworkAccessManager(self)
        self.manager.finished.connect(self.finish)
        self.installer = ReleaseInstaller(self)
        self.installer.finished.connect(self.install_failed)
        self.installer.downloaded.connect(self.download_progress)
        self.installing = False
        self.download_size = 0
        self.progress = 0.0
        self.checking = False
        self.message = "Check GitHub for a newer version of Macility."
        self.last_check = "Never checked"
        self.release_notes = ""
        self.download_url = ""

    @Property(bool, notify=changed)
    def busy(self):
        return self.checking

    @Property(str, notify=changed)
    def status(self):
        return self.message

    @Property(str, notify=changed)
    def lastCheck(self):
        return self.last_check

    @Property(str, notify=changed)
    def notes(self):
        return self.release_notes

    @Property(str, notify=changed)
    def downloadUrl(self):
        return self.download_url

    @Property(str, constant=True)
    def releasesUrl(self):
        return RELEASE_URL

    @Property(bool, constant=True)
    def canInstall(self):
        return self.installer.bundle is not None

    @Property(str, notify=changed)
    def downloadSize(self):
        if self.download_size:
            return f"{self.download_size / 1024**2:.1f} MB"
        return ""

    @Property(float, notify=changed)
    def downloadProgress(self):
        return self.progress

    @Property(bool, notify=changed)
    def downloading(self):
        return self.installing and self.download_size > 0

    def download_progress(self, byte_count):
        if self.download_size:
            self.progress = min(byte_count / self.download_size, 1.0)
            if self.progress == 1.0:
                self.message = "Verifying update… Macility will restart when ready."
            self.changed.emit()

    @Slot()
    def install(self):
        if self.checking or not self.download_url or not self.canInstall:
            return
        self.checking = True
        self.installing = True
        self.progress = 0.0
        self.message = "Downloading and verifying update… Macility will restart when ready."
        self.changed.emit()
        self.installer.start(self.download_url, self.latest_version)

    def install_failed(self, message):
        self.installing = False
        self.checking = False
        self.message = message
        self.changed.emit()

    @Slot()
    def check(self):
        if self.checking:
            return
        self.checking = True
        self.message = "Checking for updates…"
        self.release_notes = ""
        self.download_url = ""
        self.download_size = 0
        request = QNetworkRequest(QUrl(RELEASE_API))
        request.setRawHeader(b"Accept", b"application/vnd.github+json")
        request.setRawHeader(b"User-Agent", b"Macility")
        request.setTransferTimeout(15000)
        self.manager.get(request)
        self.changed.emit()

    def finish(self, reply):
        successful = False
        try:
            status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
            if status == 404:
                self.message = "No published release is available yet."
                successful = True
            elif status == 429 or (status == 403 and
                                   bytes(reply.rawHeader("X-RateLimit-Remaining")) == b"0"):
                self.message = "GitHub's update check limit has been reached. Try again later or view releases."
            elif reply.error() != QNetworkReply.NetworkError.NoError:
                self.message = f"Could not check for updates: {reply.errorString()}"
            else:
                self.read_release(json.loads(bytes(reply.readAll())))
                successful = True
        except (ValueError, TypeError, KeyError, AttributeError):
            self.message = "Could not read the latest release information."
        finally:
            self.checking = False
            timestamp = QLocale().toString(
                QDateTime.currentDateTime(), QLocale.FormatType.ShortFormat
            )
            label = "Last checked" if successful else "Last attempt failed"
            self.last_check = f"{label} · {timestamp}"
            reply.deleteLater()
            self.changed.emit()

    def read_release(self, release):
        tag = release["tag_name"]
        latest = version_parts(tag)
        if latest <= self.current_version:
            self.message = "You are up to date."
            return

        version = tag.removeprefix("v")
        self.latest_version = version
        archive = f"Macility-{version}-{platform.machine()}.zip"
        notes = release["body"]
        if notes is not None and not isinstance(notes, str):
            raise ValueError("Invalid release notes")
        available = next((asset for asset in release["assets"] if asset["name"] == archive), None)
        self.release_notes = notes or "No release notes provided."
        if available:
            size = available.get("size", 0)
            if type(size) is int and size > 0:
                self.download_size = size
            self.message = f"Macility {version} is available."
            self.download_url = f"{RELEASE_URL}/download/{tag}/{archive}"
        else:
            self.message = f"Macility {version} is available, but there is no build for this Mac."
