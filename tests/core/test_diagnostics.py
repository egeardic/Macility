from unittest.mock import Mock

from macility.core.diagnostics import LOGGER, Diagnostics


def test_local_log(qt_app, tmp_path, monkeypatch):
    diagnostics = Diagnostics(tmp_path / "logs")
    try:
        diagnostics.refresh()
        assert diagnostics.text == "No diagnostic events yet."
        LOGGER.info("Test event")
        diagnostics.refresh()
        assert "Test event" in diagnostics.text
        assert diagnostics.handler.maxBytes == 512 * 1024
        assert diagnostics.handler.backupCount == 2
        assert diagnostics.location == str(tmp_path / "logs")
        opener = Mock()
        monkeypatch.setattr("macility.core.diagnostics.QDesktopServices.openUrl", opener)
        diagnostics.openFolder()
        assert opener.call_args.args[0].toLocalFile() == diagnostics.location
    finally:
        diagnostics.close()
        diagnostics.close()


def test_log_unavailable(qt_app, tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("file")
    diagnostics = Diagnostics(blocker / "logs")
    assert "Log unavailable" in diagnostics.text
    diagnostics.refresh()
    assert "Log unavailable" in diagnostics.text
    diagnostics.close()
