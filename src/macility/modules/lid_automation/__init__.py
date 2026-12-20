from pathlib import Path

from macility.core.modules import ModuleDefinition

from .controller import LidController

MODULE = ModuleDefinition(
    identifier="lid_automation",
    name="Lid Automation",
    category="Automation",
    view=Path(__file__).parent / "View.qml",
    factory=LidController,
)
