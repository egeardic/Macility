import plistlib

from macility.core.startup import LABEL, LoginStartup


def test_startup_roundtrip(qt_app, tmp_path):
    path = tmp_path / "LaunchAgents" / "macility.plist"
    startup = LoginStartup(path, ["/usr/bin/open", "Macility.app"])
    assert not startup.enabled and startup.status == ""
    startup.setEnabled(True)
    assert startup.enabled
    assert plistlib.loads(path.read_bytes()) == {
        "Label": LABEL,
        "ProgramArguments": ["/usr/bin/open", "Macility.app"],
        "RunAtLoad": True,
        "LimitLoadToSessionType": "Aqua",
    }
    assert startup.status == "Login startup enabled"
    startup.setEnabled(False)
    startup.setEnabled(False)
    assert not startup.enabled
    assert startup.status == "Login startup disabled"


def test_startup_error(qt_app, tmp_path):
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("file")
    startup = LoginStartup(blocker / "startup.plist", ["macility"])
    startup.setEnabled(True)
    assert not startup.enabled and "Could not change" in startup.status
