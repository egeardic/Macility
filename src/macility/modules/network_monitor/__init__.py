from pathlib import Path

from macility.core.modules import ModuleDefinition

from .controller import NetworkMonitorController

MODULE = ModuleDefinition(
    identifier="network_monitor",
    name="Network Monitor",
    category="System",
    view=Path(__file__).parent / "View.qml",
    factory=NetworkMonitorController,
)
