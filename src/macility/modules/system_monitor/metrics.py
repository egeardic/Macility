"""Read system counters without blocking or requesting elevated privileges."""
import json
from dataclasses import dataclass

import psutil


@dataclass(frozen=True)
class Snapshot:
    cpu: float = -1.0
    memory: float = -1.0
    used_gib: float = 0.0
    total_gib: float = 0.0
    cores: int = 0


class SystemMetrics:
    def __init__(self):
        self.previous = None

    def sample(self):
        times = psutil.cpu_times()
        current = (sum(times), times.idle)
        cpu = -1.0
        if self.previous is not None:
            elapsed = current[0] - self.previous[0]
            if elapsed > 0:
                idle = current[1] - self.previous[1]
                cpu = min(100.0, max(0.0, 100 * (1 - idle / elapsed)))
        self.previous = current
        memory = psutil.virtual_memory()
        return Snapshot(
            cpu=cpu,
            memory=memory.percent,
            used_gib=(memory.total - memory.available) / 1024**3,
            total_gib=memory.total / 1024**3,
            cores=psutil.cpu_count() or 0,
        )


def gpu_description(data):
    devices = json.loads(data)["SPDisplaysDataType"]
    names = []
    for device in devices:
        name = device["sppci_model"]
        cores = device.get("sppci_cores")
        names.append(f"{name} · {cores} cores" if cores else name)
    return "\n".join(names) or "GPU information unavailable"
