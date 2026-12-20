import json
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QDateTime, QLocale
from PySide6.QtNetwork import QNetworkReply, QNetworkRequest

from macility.core import updates


@pytest.fixture
def checker(qt_app, monkeypatch):
    monkeypatch.setattr(updates.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(updates, "QNetworkAccessManager", Mock())
    return updates.UpdateChecker("0.1.7")


def response(data, status=200, error=QNetworkReply.NetworkError.NoError):
    reply = Mock()
    reply.attribute.return_value = status
    reply.error.return_value = error
    reply.errorString.return_value = "Network unavailable"
    reply.readAll.return_value = json.dumps(data).encode()
    return reply


def test_check_and_download(checker, monkeypatch):
    now = QDateTime.fromString("2026-12-20 16:30:00", "yyyy-MM-dd HH:mm:ss")
    monkeypatch.setattr(updates, "QDateTime", Mock(currentDateTime=lambda: now))
    timestamp = QLocale().toString(now, QLocale.FormatType.ShortFormat)
    assert not checker.busy
    assert not checker.downloadUrl
    assert checker.lastCheck == "Never checked"
    assert checker.releasesUrl == updates.RELEASE_URL
    checker.check()
    checker.check()
    assert checker.busy
    checker.manager.get.assert_called_once()
    request = checker.manager.get.call_args.args[0]
    assert request.url().toString() == updates.RELEASE_API
    assert request.transferTimeout() == 15000
    reply = response({
        "tag_name": "v0.1.10", "body": "New features", "assets": [
            {"name": "Macility-0.1.10-x86_64.zip"},
            {"name": "Macility-0.1.10-arm64.zip"},
        ],
    })
    checker.finish(reply)
    reply.deleteLater.assert_called_once()
    assert not checker.busy
    assert checker.notes == "New features"
    assert checker.status == "Macility 0.1.10 is available."
    assert checker.lastCheck == f"Last checked · {timestamp}"
    assert checker.downloadUrl == (
        f"{updates.RELEASE_URL}/download/v0.1.10/Macility-0.1.10-arm64.zip"
    )
    checker.check()
    assert not checker.downloadUrl and not checker.notes
    assert checker.lastCheck == f"Last checked · {timestamp}"


@pytest.mark.parametrize("tag", ["v0.1.7", "v0.1.6"])
def test_current_or_older(checker, tag):
    checker.finish(response({"tag_name": tag}))
    assert checker.status == "You are up to date."
    assert not checker.downloadUrl


def test_no_compatible_build(checker):
    checker.finish(response({"tag_name": "0.2.0", "body": None, "assets": []}))
    assert "no build for this Mac" in checker.status
    assert checker.notes == "No release notes provided."
    assert not checker.downloadUrl


@pytest.mark.parametrize("status,error,message", [
    (404, QNetworkReply.NetworkError.ContentNotFoundError, "No published release is available yet."),
    (None, QNetworkReply.NetworkError.TimeoutError,
     "Could not check for updates: Network unavailable"),
])
def test_network_errors(checker, status, error, message):
    checker.check()
    reply = response({}, status, error)
    checker.finish(reply)
    assert not checker.busy
    assert checker.status == message
    label = "Last checked" if status == 404 else "Last attempt failed"
    assert checker.lastCheck.startswith(f"{label} · ")
    reply.attribute.assert_called_once_with(QNetworkRequest.Attribute.HttpStatusCodeAttribute)


@pytest.mark.parametrize("status,remaining,limited", [
    (403, b"0", True), (403, b"20", False), (429, b"", True),
])
def test_rate_limit(checker, status, remaining, limited):
    reply = response({}, status, QNetworkReply.NetworkError.ContentAccessDenied)
    reply.rawHeader.return_value = remaining
    checker.finish(reply)
    assert ("limit has been reached" in checker.status) == limited
    assert checker.lastCheck.startswith("Last attempt failed · ")
    if status == 403:
        reply.rawHeader.assert_called_once_with("X-RateLimit-Remaining")


@pytest.mark.parametrize("data", [
    {}, {"tag_name": "v1.0.0-beta"}, {"tag_name": 123},
    {"tag_name": "v1.0.0", "body": 123, "assets": []},
    {"tag_name": "v1.0.0", "body": "", "assets": None},
])
def test_invalid_release(checker, data):
    checker.finish(response(data))
    assert checker.status == "Could not read the latest release information."
    assert checker.lastCheck.startswith("Last attempt failed · ")
    assert not checker.downloadUrl


def test_invalid_json(checker):
    reply = response({})
    reply.readAll.return_value = b"invalid json"
    checker.finish(reply)
    assert checker.status == "Could not read the latest release information."


def test_install(checker):
    checker.installer.bundle = None
    checker.installer.start = Mock()
    checker.install()
    checker.download_url = "https://example.com/update.zip"
    checker.latest_version = "0.1.10"
    checker.install()
    assert not checker.canInstall
    checker.installer.bundle = Mock()
    assert checker.canInstall
    checker.install()
    assert checker.busy
    checker.install()
    checker.installer.start.assert_called_once_with(checker.download_url, "0.1.10")
    checker.installer.finished.emit("Failed")
    assert not checker.busy
    assert checker.status == "Failed"


@pytest.mark.parametrize("size,expected", [(1048576, "1.0 MB"), (0, ""), ("invalid", "")])
def test_download_progress(checker, size, expected):
    checker.finish(response({"tag_name": "v0.1.11", "body": "Notes", "assets": [
        {"name": "Macility-0.1.11-arm64.zip", "size": size}
    ]}))
    assert checker.downloadSize == expected
    assert not checker.downloading
    checker.installer.bundle = Mock()
    checker.installer.start = Mock()
    checker.install()
    assert checker.downloading == bool(expected)
    checker.installer.downloaded.emit(524288)
    assert checker.downloadProgress == (0.5 if expected else 0)
    checker.installer.downloaded.emit(1048577)
    assert checker.downloadProgress == (1.0 if expected else 0)
    if expected:
        assert checker.status.startswith("Verifying update")
    checker.install_failed("Failed")
    assert not checker.downloading
    checker.check()
    assert not checker.downloadSize
