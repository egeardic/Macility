import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from macility.core.permissions import LockPermissions


@pytest.fixture(autouse=True)
def mock_lock_permissions(monkeypatch):
    monkeypatch.setattr(
        "macility.modules.lid_automation.controller.check_lock_permissions",
        lambda _: LockPermissions("Allowed", True),
    )


@pytest.fixture(scope="session")
def qt_app():
    return QApplication.instance() or QApplication([])
