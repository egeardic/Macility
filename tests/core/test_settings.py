from unittest.mock import Mock

import pytest

from macility.core.settings import APPEARANCES, AppSettings, write_json


def test_appearance_persistence(qt_app, tmp_path):
    path = tmp_path / "application.json"
    hints = Mock()
    settings = AppSettings(path, hints)
    assert settings.appearance == "System"
    hints.setColorScheme.assert_called_with(APPEARANCES["System"])
    settings.setAppearance("Invalid")
    settings.setAppearance("System")
    assert not path.exists()
    settings.setAppearance("Dark")
    assert settings.appearance == "Dark" and settings.status == ""
    hints.setColorScheme.assert_called_with(APPEARANCES["Dark"])
    reopened = AppSettings(path, hints)
    assert reopened.appearance == "Dark"
    reopened.setAppearance("Light")
    assert reopened.appearance == "Light"
    reopened.setAppearance("System")
    assert reopened.appearance == "System"


@pytest.mark.parametrize("data", [{"appearance": "unknown"}, {}, {"appearance": []}])
def test_invalid_appearance(qt_app, tmp_path, data):
    path = tmp_path / "settings.json"
    write_json(path, data)
    settings = AppSettings(path, Mock())
    assert settings.appearance == "System"
    assert "Could not load" in settings.status


def test_appearance_write_error(qt_app, tmp_path, monkeypatch):
    settings = AppSettings(tmp_path / "settings.json", Mock())
    monkeypatch.setattr(
        "macility.core.settings.write_json", Mock(side_effect=OSError("read-only"))
    )
    settings.setAppearance("Dark")
    assert settings.appearance == "System"
    assert "Could not save" in settings.status
