from dataclasses import replace
from types import SimpleNamespace

import pytest

from macility.core import modules
from macility.modules.lid_automation import MODULE
from macility.modules.system_monitor import MODULE as SYSTEM_MONITOR


def test_discover(monkeypatch):
    assert modules.discover() == [MODULE, SYSTEM_MONITOR]
    monkeypatch.setattr(modules, "iter_modules", lambda _: [
        SimpleNamespace(ispkg=False, name="ordinary_file"),
        SimpleNamespace(ispkg=True, name="lid_automation"),
        SimpleNamespace(ispkg=True, name="lid_automation"),
    ])
    with pytest.raises(ValueError, match="Duplicate"):
        modules.discover()


def test_registry(qt_app, tmp_path):
    with pytest.raises(ValueError, match="No modules"):
        modules.ModuleRegistry([], tmp_path)
    other = replace(MODULE, identifier="other", name="Other")
    registry = modules.ModuleRegistry([MODULE, other], tmp_path)
    assert registry.catalogue == [
        {"name": "Lid Automation", "category": "Automation"},
        {"name": "Other", "category": "Automation"},
    ]
    assert registry.categories == ["All Tools", "System", "Productivity", "Devices", "Automation"]
    all_tools = registry.tools("All Tools")
    assert len(all_tools) == 11
    assert [entry["index"] for entry in registry.tools("Automation")] == [-1, 0, 1]
    assert all(entry["index"] == -1 for entry in registry.tools("System"))
    assert registry.selectedIndex == 0
    assert registry.controller.path == tmp_path / "lid_automation.json"
    assert registry.view.toLocalFile() == str(MODULE.view)
    registry.select(0)
    registry.select(-1)
    registry.select(2)
    assert registry.selectedIndex == 0
    registry.select(1)
    assert registry.controller.path == tmp_path / "other.json"
    registry.restore()
    assert not any(c.running for c in registry.controllers)
    registry.shutdown()
