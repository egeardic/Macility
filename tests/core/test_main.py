import runpy
import tomllib
from pathlib import Path
from unittest.mock import Mock

import pytest

from macility import main


def test_application_version(monkeypatch):
    project = Path(__file__).resolve().parents[2] / "pyproject.toml"
    expected = tomllib.loads(project.read_text())["project"]["version"]
    assert main.application_version() == expected
    monkeypatch.setattr(main.Path, "is_file", lambda _: False)
    monkeypatch.setattr(main, "version", lambda _: "0.1.4")
    assert main.application_version() == "0.1.4"


def test_login_command(monkeypatch):
    monkeypatch.setattr(main.sys, "frozen", True, raising=False)
    monkeypatch.setattr(main.sys, "executable", "/Applications/Macility.app/Contents/MacOS/Macility")
    assert main.login_command()[2] == "/Applications/Macility.app"
    monkeypatch.setattr(main.sys, "frozen", False)
    monkeypatch.setattr(main.Path, "is_dir", lambda _: True)
    assert main.login_command()[:2] == ["/usr/bin/open", "-a"]
    monkeypatch.setattr(main.Path, "is_dir", lambda _: False)
    assert main.login_command()[1:] == ["-m", "macility", "--background"]


@pytest.mark.parametrize("loaded,tray_available,background", [
    (False, False, False),
    (True, False, False),
    (True, False, True),
    (True, True, False),
    (True, True, True),
])
def test_main(monkeypatch, qt_app, loaded, tray_available, background):
    app = Mock()
    app.applicationVersion.return_value = "0.1.7"
    engine = Mock()
    window = Mock()
    registry = Mock()
    engine.rootObjects.return_value = [window] if loaded else []
    app.exec.return_value = 7
    tray = Mock()
    monkeypatch.setattr(main, "QApplication", Mock(return_value=app))
    monkeypatch.setattr(main, "QQmlApplicationEngine", Mock(return_value=engine))
    monkeypatch.setattr(main, "ModuleRegistry", Mock(return_value=registry))
    monkeypatch.setattr(main, "LoginStartup", Mock())
    monkeypatch.setattr(main, "AppSettings", Mock())
    monkeypatch.setattr(main, "Diagnostics", Mock())
    monkeypatch.setattr(main, "discover", Mock())
    monkeypatch.setattr(main, "delete", Mock())
    monkeypatch.setattr(main, "MenuBar", Mock(return_value=tray))
    monkeypatch.setattr(
        main, "QSystemTrayIcon", Mock(isSystemTrayAvailable=lambda: tray_available)
    )
    monkeypatch.setattr(main.sys, "argv", ["macility"] + (["--background"] if background else []))
    assert main.main() == (7 if loaded else 1)
    assert not app.setWindowIcon.call_args.args[0].isNull()
    main.delete.assert_called_once_with(engine)
    if loaded:
        registry.restore.assert_called_once()
        registry.shutdown.assert_called_once()
        assert window.show.called == (not background or not tray_available)
        assert tray.tray.hide.called == tray_available


def test_entrypoint(monkeypatch):
    monkeypatch.setattr(main, "main", lambda: 9)
    with pytest.raises(SystemExit) as error:
        runpy.run_module("macility", run_name="__main__")
    assert error.value.code == 9


@pytest.mark.parametrize("states,expected", [
    ([True, True, True, True], 0),
    ([False], 1),
    ([True, True, True, False], 1),
])
def test_verify_views(states, expected):
    window = Mock()
    window.property.side_effect = states
    registry = Mock()
    registry.definitions = [Mock(identifier="lid")]
    assert main.verify_views(window, registry) == expected


def test_main_smoke_test(monkeypatch, qt_app):
    app = Mock()
    app.applicationVersion.return_value = "0.1.7"
    engine = Mock()
    engine.rootObjects.return_value = [Mock()]
    monkeypatch.setattr(main, "QApplication", Mock(return_value=app))
    monkeypatch.setattr(main, "QQmlApplicationEngine", Mock(return_value=engine))
    monkeypatch.setattr(main, "ModuleRegistry", Mock())
    monkeypatch.setattr(main, "LoginStartup", Mock())
    monkeypatch.setattr(main, "AppSettings", Mock())
    monkeypatch.setattr(main, "Diagnostics", Mock())
    monkeypatch.setattr(main, "discover", Mock())
    monkeypatch.setattr(main, "delete", Mock())
    monkeypatch.setattr(main, "verify_views", Mock(return_value=0))
    monkeypatch.setattr(main.sys, "argv", ["macility", "--smoke-test"])
    assert main.main() == 0
    app.exec.assert_not_called()
    main.ModuleRegistry.return_value.restore.assert_not_called()
