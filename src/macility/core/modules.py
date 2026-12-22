"""Module metadata, discovery and lifecycle."""
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from pkgutil import iter_modules
from typing import Protocol

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from macility import modules

from .catalogue import CATEGORIES, catalogue_entries


class ModuleController(Protocol):
    running: bool
    changed: Signal
    def start(self) -> None: ...
    def stop(self) -> None: ...
    def restore(self) -> None: ...
    def shutdown(self) -> None: ...


@dataclass(frozen=True)
class ModuleDefinition:
    identifier: str
    name: str
    category: str
    view: Path
    factory: type[ModuleController]


def discover():
    definitions = []
    for package in iter_modules(modules.__path__):
        if package.ispkg:
            definitions.append(import_module(f"{modules.__name__}.{package.name}").MODULE)
    if len({item.identifier for item in definitions}) != len(definitions):
        raise ValueError("Duplicate module identifier")
    return definitions


class ModuleRegistry(QObject):
    selectedChanged = Signal()
    activeToolsChanged = Signal()

    def __init__(self, definitions, config_dir):
        super().__init__()
        if not definitions:
            raise ValueError("No modules discovered")
        self.definitions = definitions
        self.controllers = [
            definition.factory(config_dir / f"{definition.identifier}.json")
            for definition in definitions
        ]
        self.index = 0
        self._active_indices = ()
        for controller in self.controllers:
            controller.changed.connect(self._refresh_active_tools)
        self._refresh_active_tools()

    @Property("QVariantList", constant=True)
    def catalogue(self):
        return [{"name": item.name, "category": item.category} for item in self.definitions]

    @Slot()
    def _refresh_active_tools(self):
        active = tuple(index for index, controller in enumerate(self.controllers) if controller.running)
        if active != self._active_indices:
            self._active_indices = active
            self.activeToolsChanged.emit()

    @Property("QVariantList", notify=activeToolsChanged)
    def activeTools(self):
        return [{"name": self.definitions[index].name, "index": index}
                for index in self._active_indices]

    @Property("QStringList", constant=True)
    def categories(self):
        return list(CATEGORIES)

    @Slot(str, result="QVariantList")
    def tools(self, category):
        return catalogue_entries(self.definitions, category)

    @Property(int, notify=selectedChanged)
    def selectedIndex(self):
        return self.index

    @Property(QObject, notify=selectedChanged)
    def controller(self):
        return self.controllers[self.index]

    @Property(QUrl, notify=selectedChanged)
    def view(self):
        return QUrl.fromLocalFile(str(self.definitions[self.index].view))

    @Slot(int)
    def select(self, index):
        if 0 <= index < len(self.controllers) and index != self.index:
            self.index = index
            self.selectedChanged.emit()

    def restore(self):
        for controller in self.controllers:
            controller.restore()

    def shutdown(self):
        for controller in self.controllers:
            controller.shutdown()
