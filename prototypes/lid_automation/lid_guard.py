import json
import time
from pathlib import Path
from datetime import datetime
from pybooklid import LidSensor

BASE = Path(__file__).parent
CONFIG = json.loads((BASE / "config.json").read_text())

THRESHOLD = CONFIG["threshold"]
HYSTERESIS = CONFIG["hysteresis"]
INTERVAL = CONFIG["interval"]
DRY_RUN = CONFIG["dry_run"]

armed = False

def log(message):
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)

log(f"Lid Guard started | Threshold: {THRESHOLD}°")
log(f"Mode: {'DRY RUN' if DRY_RUN else 'ACTIVE'}")

try:
    with LidSensor() as sensor:
        while True:
            angle = sensor.read_angle()

            if angle is None:
                log("Sensor unavailable; waiting...")
                time.sleep(INTERVAL)
                continue

            log(f"Angle: {angle:.1f}°")

            if angle > THRESHOLD + HYSTERESIS:
                if not armed:
                    armed = True
                    log("Trigger armed")

            elif angle < THRESHOLD and armed:
                armed = False

                if DRY_RUN:
                    log("WOULD LOCK SCREEN - dry run")
                else:
                    log("Locking screen...")
                    import subprocess
                    subprocess.run([
                        "osascript", "-e",
                        'tell application "System Events" to keystroke "q" using {control down, command down}'
                    ], check=True)

            time.sleep(INTERVAL)

except KeyboardInterrupt:
    log("Stopped")
except Exception as error:
    log(f"ERROR: {error}")
    raise
