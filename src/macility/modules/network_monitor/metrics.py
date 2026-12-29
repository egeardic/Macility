"""Read the primary macOS interface and its cumulative byte counters."""
from dataclasses import dataclass

import objc
import psutil
from Foundation import NSBundle

_api = {}
objc.loadBundleFunctions(
    NSBundle.bundleWithPath_("/System/Library/Frameworks/SystemConfiguration.framework"),
    _api,
    [("SCDynamicStoreCopyValue", b"@@@", "", {"retval": {"already_cfretained": True}})],
)


@dataclass(frozen=True)
class Counters:
    interface: str
    name: str
    received: int
    sent: int


def read_counters():
    lookup = _api["SCDynamicStoreCopyValue"]
    for protocol in ("IPv4", "IPv6"):
        state = lookup(None, f"State:/Network/Global/{protocol}") or {}
        interface = state.get("PrimaryInterface")
        if interface:
            service_id = state.get("PrimaryService")
            service = {}
            if service_id:
                service = lookup(None, "Setup:/Network/Service/" + service_id) or {}
            name = service.get("UserDefinedName") or interface
            counters = psutil.net_io_counters(pernic=True, nowrap=False)[interface]
            return Counters(interface, name, counters.bytes_recv, counters.bytes_sent)
    return None
