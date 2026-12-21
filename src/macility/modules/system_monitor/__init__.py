from pathlib import Path

from macility.core.modules import ModuleDefinition

from .controller import SystemMonitorController

MODULE = ModuleDefinition(
    identifier="system_monitor",
    name="System Monitor",
    category="System",
    view=Path(__file__).parent / "View.qml",
    factory=SystemMonitorController,
)
