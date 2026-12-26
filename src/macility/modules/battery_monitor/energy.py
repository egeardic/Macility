"""Estimate recent process power from macOS libproc energy counters."""
import ctypes as c
import time
from collections import defaultdict

from AppKit import NSWorkspace


class Usage(c.Structure):
    # sys/resource.h, rusage_info_v6. Reserve space for the fields after ri_energy_nj.
    _fields_ = [
        ("uuid", c.c_uint8 * 16),
        ("before_start", c.c_uint64 * 8),
        ("start", c.c_uint64),
        ("before_energy", c.c_uint64 * 31),
        ("energy_nj", c.c_uint64),
        ("remaining", c.c_uint64 * 24),
    ]


_libproc = c.CDLL("/usr/lib/libproc.dylib")
_libproc.proc_pid_rusage.argtypes = [c.c_int, c.c_int, c.POINTER(Usage)]
_libproc.proc_listchildpids.argtypes = [c.c_int, c.c_void_p, c.c_int]


def snapshot():
    roots = {app.processIdentifier(): str(app.localizedName() or "Unnamed app")
             for app in NSWorkspace.sharedWorkspace().runningApplications()
             if app.activationPolicy() == 0}
    pending = list(roots.items())
    seen = set(roots)
    readings = {}
    usage = Usage()
    children = (c.c_int * 512)()
    while pending:
        pid, name = pending.pop()
        if _libproc.proc_pid_rusage(pid, 6, c.byref(usage)) == 0:
            readings[pid, usage.start, name] = usage.energy_nj
        count = _libproc.proc_listchildpids(pid, children, c.sizeof(children))
        for child in children[:max(0, count)]:
            if child not in seen:
                seen.add(child)
                pending.append((child, name))
    return readings


class AppEnergy:
    def __init__(self):
        self.previous = {}
        self.timestamp = None

    def sample(self):
        current = snapshot()
        now = time.monotonic_ns()
        previous, start = self.previous, self.timestamp
        self.previous, self.timestamp = current, now
        if not current:
            return [], "App energy readings unavailable on this Mac."
        if not previous or start is None or now <= start:
            return [], "Measuring app activity…"
        totals = defaultdict(int)
        for key, energy in current.items():
            delta = energy - previous.get(key, energy)
            if delta > 0:
                totals[key[2]] += delta
        # Nanojoules divided by nanoseconds gives average watts.
        ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
        rows = [{"name": name, "watts": energy / (now - start)} for name, energy in ranked[:5]]
        if not rows:
            return [], "No measurable app activity in this interval."
        seconds = round((now - start) / 1e9)
        return rows, f"Estimated process power over the last {seconds} s, including child processes."
