import tempfile
import unittest
from pathlib import Path

from macility.modules.lid_automation.behavior import (
    Settings,
    Trigger,
    load_settings,
    save_settings,
)


class LidBehaviorTests(unittest.TestCase):
    def test_trigger_and_rearm(self):
        trigger = Trigger()
        settings = Settings()
        for angle in (20, 45, 50):
            self.assertFalse(trigger.update(angle, settings))
        self.assertFalse(trigger.update(51, settings))
        self.assertTrue(trigger.armed)
        self.assertFalse(trigger.update(45, settings))
        self.assertTrue(trigger.update(44, settings))
        self.assertFalse(trigger.update(10, settings))
        self.assertFalse(trigger.update(51, settings))
        self.assertTrue(trigger.update(44, settings))

    def test_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "settings.json"
            self.assertEqual(load_settings(path), Settings())
            settings = Settings(60, 10, 2, False)
            save_settings(path, settings)
            self.assertEqual(load_settings(path), settings)
            save_settings(path, Settings())
            self.assertEqual(load_settings(path), Settings())

    def test_invalid_settings(self):
        for values in (
            {"threshold": 0}, {"threshold": 180},
            {"hysteresis": -1}, {"hysteresis": 21},
            {"threshold": 170, "hysteresis": 10},
            {"interval": 0}, {"interval": 11},
        ):
            with self.subTest(values=values), self.assertRaises(ValueError):
                Settings(**values)

    def test_invalid_types(self):
        for values in (
            {"threshold": 45.5}, {"hysteresis": "5"}, {"interval": True},
            {"interval": "1"}, {"dry_run": "false"}, {"enabled": 1},
        ):
            with self.subTest(values=values), self.assertRaises(TypeError):
                Settings(**values)


if __name__ == "__main__":
    unittest.main()
