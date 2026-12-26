"""Read the internal battery from a single macOS power source snapshot."""
from dataclasses import dataclass

import objc
from Foundation import NSBundle

# The two Copy functions transfer ownership. The description belongs to the snapshot.
_owned = {"retval": {"already_cfretained": True}}
_api = {}
objc.loadBundleFunctions(
    NSBundle.bundleWithPath_("/System/Library/Frameworks/IOKit.framework"),
    _api,
    [
        ("IOPSCopyPowerSourcesInfo", b"@", "", _owned),
        ("IOPSCopyPowerSourcesList", b"@@", "", _owned),
        ("IOPSGetPowerSourceDescription", b"@@@"),
    ],
)


@dataclass(frozen=True)
class Battery:
    percent: int
    state: str
    estimate: str = ""


def read_battery():
    info = _api["IOPSCopyPowerSourcesInfo"]()
    if info is None:
        raise OSError("Power sources unavailable")
    for source in _api["IOPSCopyPowerSourcesList"](info) or ():
        data = _api["IOPSGetPowerSourceDescription"](info, source)
        if data and data.get("Type") == "InternalBattery" and data.get("Is Present"):
            return parse_battery(data)
    return None


def parse_battery(data):
    current = data["Current Capacity"]
    maximum = data["Max Capacity"]
    if not 0 <= current <= maximum or maximum <= 0:
        raise ValueError("Invalid battery capacity")
    percent = round(100 * current / maximum)
    if data["Is Charging"]:
        state = "Charging"
        minutes = data.get("Time to Full Charge")
        suffix = "until full"
    elif data["Power Source State"] == "Battery Power":
        state = "Discharging"
        minutes = data.get("Time to Empty")
        suffix = "remaining"
    elif data["Power Source State"] == "AC Power":
        return Battery(percent, "Fully charged" if current == maximum else "Plugged in · Not charging")
    else:
        return Battery(percent, "Power source unknown")

    estimate = ""
    if minutes and minutes > 0:
        hours, remainder = divmod(int(minutes), 60)
        duration = f"{hours} h {remainder} min" if hours else f"{remainder} min"
        estimate = f"About {duration} {suffix}"
    return Battery(percent, state, estimate)
