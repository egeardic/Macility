"""Lid automation settings and trigger logic."""
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from macility.core.settings import write_json


@dataclass(frozen=True)
class Settings:
    threshold: int = 45
    hysteresis: int = 5
    interval: float = 1.0
    dry_run: bool = True
    enabled: bool = False

    def __post_init__(self):
        if type(self.threshold) is not int or type(self.hysteresis) is not int:
            raise TypeError("Threshold and hysteresis must be whole numbers.")
        if isinstance(self.interval, bool) or not isinstance(self.interval, (int, float)):
            raise TypeError("Polling interval must be a number.")
        if not 5 <= self.threshold <= 170:
            raise ValueError("Threshold must be between 5° and 170°.")
        if not 0 <= self.hysteresis <= min(20, 179 - self.threshold):
            raise ValueError("Hysteresis exceeds the available angle range.")
        if not 0.25 <= self.interval <= 10:
            raise ValueError("Polling interval must be between 0.25 and 10 seconds.")
        if not isinstance(self.dry_run, bool) or not isinstance(self.enabled, bool):
            raise TypeError("Dry run and enabled must be booleans.")


def load_settings(path: Path) -> Settings:
    if not path.exists():
        return Settings()
    return Settings(**json.loads(path.read_text()))


def save_settings(path: Path, settings: Settings) -> None:
    write_json(path, asdict(settings))


class Trigger:
    def __init__(self):
        self.armed = False

    def update(self, angle: float, settings: Settings) -> bool:
        if angle > settings.threshold + settings.hysteresis:
            self.armed = True
        elif angle < settings.threshold and self.armed:
            self.armed = False
            return True
        return False
