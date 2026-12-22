from collections import namedtuple
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from macility.modules.system_monitor import metrics


@pytest.mark.parametrize("second,idle,expected", [
    (20, 5, 50.0), (10, 0, -1.0), (20, 20, 0.0), (20, -1, 100.0),
])
def test_sample(monkeypatch, second, idle, expected):
    times = namedtuple("Times", "user idle")
    monkeypatch.setattr(metrics.psutil, "cpu_times", Mock(side_effect=[
        times(5, 5), [times(5, 5)],
        times(second - 5 - idle, 5 + idle), [times(second - 5 - idle, 5 + idle)],
    ]))
    monkeypatch.setattr(metrics.psutil, "virtual_memory", lambda: SimpleNamespace(
        total=16 * 1024**3, available=4 * 1024**3, percent=75, wired=2 * 1024**3,
        active=3 * 1024**3, inactive=4 * 1024**3,
    ))
    monkeypatch.setattr(metrics.psutil, "cpu_count", Mock(side_effect=[10, None]))
    hardware = Mock()
    hardware.memory_pressure.return_value = "Normal"
    hardware.gpu_statistics.return_value = (10, 0.5, 1.5)
    hardware.hottest.return_value = 45
    monkeypatch.setattr(metrics.psutil, "swap_memory", lambda: SimpleNamespace(
        used=metrics.GIB, total=2 * metrics.GIB,
    ))
    sampler = metrics.SystemMetrics(lambda: hardware)
    assert sampler.sample() == metrics.Snapshot(-1, 75, 12, 16, 10, (-1,), 4, 2,
                                                1, 2, "Normal", 10, 45, 45, 3, 4, 0.5, 1.5)
    assert sampler.sample() == metrics.Snapshot(expected, 75, 12, 16, 0, (expected,), 4, 2,
                                                1, 2, "Normal", 10, 45, 45, 3, 4, 0.5, 1.5)
    sampler.close()
    hardware.close.assert_called_once()


def test_unavailable_native(monkeypatch):
    monkeypatch.setattr(metrics.psutil, "swap_memory", Mock(side_effect=OSError()))
    sampler = metrics.SystemMetrics(Mock(side_effect=OSError()))
    sample = sampler.sample()
    assert sample.swap_used == sample.swap_total == -1
    assert sample.pressure == "Unavailable"
    assert sample.gpu == sample.cpu_temperature == sample.gpu_temperature == -1
    sampler.close()


def test_gpu_description():
    assert metrics.gpu_description(b'{"SPDisplaysDataType": []}') == "GPU information unavailable"
    assert metrics.gpu_description(b'''{"SPDisplaysDataType": [
        {"sppci_model": "Apple M1 Pro", "sppci_cores": "16"},
        {"sppci_model": "AMD"}]}''') == "Apple M1 Pro · 16 cores\nAMD"
