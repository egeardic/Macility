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
        times(5, 5), times(second - 5 - idle, 5 + idle),
    ]))
    monkeypatch.setattr(metrics.psutil, "virtual_memory", lambda: SimpleNamespace(
        total=16 * 1024**3, available=4 * 1024**3, percent=75,
    ))
    monkeypatch.setattr(metrics.psutil, "cpu_count", Mock(side_effect=[10, None]))
    sampler = metrics.SystemMetrics()
    assert sampler.sample() == metrics.Snapshot(-1, 75, 12, 16, 10)
    assert sampler.sample() == metrics.Snapshot(expected, 75, 12, 16, 0)


def test_gpu_description():
    assert metrics.gpu_description(b'{"SPDisplaysDataType": []}') == "GPU information unavailable"
    assert metrics.gpu_description(b'''{"SPDisplaysDataType": [
        {"sppci_model": "Apple M1 Pro", "sppci_cores": "16"},
        {"sppci_model": "AMD"}]}''') == "Apple M1 Pro · 16 cores\nAMD"
