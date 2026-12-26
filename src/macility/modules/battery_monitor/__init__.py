from pathlib import Path

from macility.core.modules import ModuleDefinition

from .controller import BatteryMonitorController

MODULE = ModuleDefinition(
    identifier="battery_monitor",
    name="Battery Monitor",
    category="System",
    view=Path(__file__).parent / "View.qml",
    factory=BatteryMonitorController,
)
