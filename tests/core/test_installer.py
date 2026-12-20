import plistlib
from pathlib import Path
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QProcess

from macility.core import installer


@pytest.fixture
def updater(qt_app, tmp_path, monkeypatch):
    bundle = tmp_path / "Macility.app"
    bundle.mkdir()
    monkeypatch.setattr(installer, "installed_bundle", lambda: bundle)
    obj = installer.ReleaseInstaller()
    obj.process = Mock()
    obj.start("https://example.com/update.zip", "0.1.10")
    obj.process.start.assert_called_once()
    yield obj
    obj.timer.stop()


def test_bundle(monkeypatch):
    monkeypatch.setattr(installer.sys, "frozen", False, raising=False)
    assert installer.installed_bundle() is None
    monkeypatch.setattr(installer.sys, "frozen", True)
    monkeypatch.setattr(installer.sys, "executable", "/Applications/Macility.app/Contents/MacOS/Macility")
    assert installer.installed_bundle() == Path("/Applications/Macility.app")


def test_stage_failure(updater, monkeypatch):
    monkeypatch.setattr(installer.tempfile, "mkdtemp", Mock(side_effect=PermissionError("denied")))
    messages = []
    updater.finished.connect(messages.append)
    updater.start("url", "0.1.10")
    assert "denied" in messages[0]
    updater.fail("again")
    assert updater.stage is None


def test_process_error(updater):
    updater.process_error(QProcess.ProcessError.Crashed)
    assert updater.stage is not None
    updater.process_error(QProcess.ProcessError.FailedToStart)
    assert updater.stage is None


@pytest.mark.parametrize("code,status", [(1, QProcess.ExitStatus.NormalExit), (0, QProcess.ExitStatus.CrashExit)])
def test_failed_download(updater, code, status):
    updater.process.readAllStandardError.return_value = b"failed"
    updater.prepared(code, status)
    assert updater.stage is None


@pytest.mark.parametrize("mode", ["missing", "invalid", "wrong", "launch_failed", "success"])
def test_prepared(updater, monkeypatch, mode):
    info = updater.stage / "Macility.app/Contents/Info.plist"
    info.parent.mkdir(parents=True)
    if mode != "missing":
        info.write_bytes(b"invalid" if mode == "invalid" else plistlib.dumps({
            "CFBundleIdentifier": "com.macility.app",
            "CFBundleShortVersionString": "0.1.9" if mode == "wrong" else "0.1.10",
        }))
    monkeypatch.setattr(installer.QProcess, "startDetached", Mock(return_value=(mode != "launch_failed", 42)))
    app = Mock()
    monkeypatch.setattr(installer, "QCoreApplication", app)
    updater.prepared(0, QProcess.ExitStatus.NormalExit)
    if mode == "success":
        app.quit.assert_called_once()
        assert updater.stage is not None
    else:
        app.quit.assert_not_called()
        assert updater.stage is None


@pytest.mark.parametrize("launch_success", [True, False])
def test_replacement_script(tmp_path, launch_success):
    import subprocess

    bundle = tmp_path / "Macility.app"
    stage = tmp_path / "stage"
    incoming = stage / "Macility.app"
    bundle.mkdir()
    incoming.mkdir(parents=True)
    (bundle / "old").touch()
    (incoming / "new").touch()
    launcher = tmp_path / "launcher"
    launcher.write_text("#!/bin/sh\n" + (
        "exit 0\n" if launch_success else 'test -f "$1/old"\n'
    ))
    launcher.chmod(0o755)
    script = installer.REPLACE.replace("/usr/bin/open", str(launcher)).replace(
        "/usr/bin/osascript", "/usr/bin/true"
    )
    result = subprocess.run(["/bin/sh", "-c", script, "update", "99999999", str(bundle), str(stage)], check=False)
    assert result.returncode == (0 if launch_success else 1)
    assert (bundle / ("new" if launch_success else "old")).exists()
    assert stage.exists() != launch_success


def test_report_progress(updater):
    sizes = []
    updater.downloaded.connect(sizes.append)
    updater.report_progress()
    assert not sizes
    (updater.stage / "release.zip").write_bytes(b"data")
    updater.report_progress()
    assert sizes == [4.0]
