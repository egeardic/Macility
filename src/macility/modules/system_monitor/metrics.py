"""Read system counters without blocking or requesting elevated privileges."""
import json
from dataclasses import dataclass

import psutil

from .native import CPU_KEYS, GPU_KEYS, NativeMetrics

GIB = 1024**3


@dataclass(frozen=True)
class Snapshot:
    cpu: float = -1.0
    memory: float = -1.0
    used_gib: float = 0.0
    total_gib: float = 0.0
    cores: int = 0
    per_core: tuple = ()
    available_gib: float = 0.0
    wired_gib: float = 0.0
    swap_used: float = -1.0
    swap_total: float = -1.0
    pressure: str = "Unavailable"
    gpu: float = -1.0
    cpu_temperature: float = -1.0
    gpu_temperature: float = -1.0
    active_gib: float = 0.0
    inactive_gib: float = 0.0
    gpu_used_gib: float = -1.0
    gpu_allocated_gib: float = -1.0


def utilization(previous, current):
    elapsed = sum(current) - sum(previous)
    if elapsed <= 0:
        return -1.0
    return min(100.0, max(0.0, 100 * (1 - (current.idle - previous.idle) / elapsed)))


class SystemMetrics:
    def __init__(self, native_factory=NativeMetrics):
        self.previous = None
        self.previous_cores = None
        try:
            self.native = native_factory()
        except (OSError, AttributeError):
            self.native = None

    def sample(self):
        times = psutil.cpu_times()
        cores = psutil.cpu_times(percpu=True)
        cpu = -1.0 if self.previous is None else utilization(self.previous, times)
        per_core = tuple(-1.0 for _ in cores) if self.previous_cores is None else tuple(
            utilization(old, new) for old, new in zip(self.previous_cores, cores)
        )
        self.previous = times
        self.previous_cores = cores
        memory = psutil.virtual_memory()
        try:
            swap = psutil.swap_memory()
            swap_used, swap_total = swap.used / GIB, swap.total / GIB
        except (OSError, psutil.Error):
            swap_used = swap_total = -1.0
        gpu, gpu_used, gpu_allocated = self.native.gpu_statistics() if self.native else (-1.0, -1.0, -1.0)
        return Snapshot(
            cpu=cpu, memory=memory.percent, used_gib=(memory.total - memory.available) / GIB,
            total_gib=memory.total / GIB, cores=psutil.cpu_count() or 0, per_core=per_core,
            available_gib=memory.available / GIB, wired_gib=memory.wired / GIB,
            swap_used=swap_used, swap_total=swap_total,
            pressure=self.native.memory_pressure() if self.native else "Unavailable",
            gpu=gpu, gpu_used_gib=gpu_used, gpu_allocated_gib=gpu_allocated,
            cpu_temperature=self.native.hottest(CPU_KEYS) if self.native else -1.0,
            gpu_temperature=self.native.hottest(GPU_KEYS) if self.native else -1.0,
            active_gib=memory.active / GIB, inactive_gib=memory.inactive / GIB,
        )

    def close(self):
        if self.native:
            self.native.close()


def gpu_description(data):
    devices = json.loads(data)["SPDisplaysDataType"]
    names = []
    for device in devices:
        name = device["sppci_model"]
        cores = device.get("sppci_cores")
        names.append(f"{name} · {cores} cores" if cores else name)
    return "\n".join(names) or "GPU information unavailable"
