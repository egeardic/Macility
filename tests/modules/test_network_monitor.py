from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from macility.modules.network_monitor import metrics
from macility.modules.network_monitor.controller import NetworkMonitorController, format_rate
from macility.modules.network_monitor.metrics import Counters

WIFI = Counters("en0", "Wi-Fi", 1000, 2000)


def test_primary_connection(monkeypatch):
    store = {}
    monkeypatch.setitem(metrics._api, "SCDynamicStoreCopyValue", lambda _, key: store.get(key))
    counters = Mock(return_value={"en0": SimpleNamespace(bytes_recv=1000, bytes_sent=2000)})
    monkeypatch.setattr(metrics.psutil, "net_io_counters", counters)
    assert metrics.read_counters() is None
    counters.assert_not_called()
    store["State:/Network/Global/IPv6"] = {"PrimaryInterface": "en0"}
    assert metrics.read_counters() == Counters("en0", "en0", 1000, 2000)
    counters.assert_called_once_with(pernic=True, nowrap=False)
    store["State:/Network/Global/IPv4"] = {"PrimaryInterface": "en0", "PrimaryService": "wifi"}
    store["Setup:/Network/Service/wifi"] = {"UserDefinedName": "Wi-Fi"}
    assert metrics.read_counters() == WIFI


def test_lifecycle_and_rates(qt_app, tmp_path):
    path = tmp_path / "network_monitor.json"
    reader = Mock(return_value=WIFI)
    clock = Mock(return_value=1)
    monitor = NetworkMonitorController(path, reader, clock)
    monitor.restore()
    monitor.poll()
    reader.assert_not_called()
    assert not monitor.running and not monitor.connected
    assert monitor.download == monitor.upload == monitor.peakLabel == "—"
    assert monitor.samples == [] and monitor.peak == 0
    monitor.start()
    monitor.start()
    reader.assert_called_once()
    assert monitor.running and monitor.connected and monitor.timer.interval() == 2000
    assert monitor.connection == "Wi-Fi · en0"
    assert monitor.samples == []
    reader.return_value = Counters("en0", "Wi-Fi", 3_001_000, 5000)
    clock.return_value = 4
    monitor.poll()
    assert monitor.download == monitor.peakLabel == "1.0 MB/s"
    assert monitor.upload == "1.0 kB/s"
    assert monitor.samples == [{"download": 1_000_000, "upload": 1000}]
    for i in range(60):
        clock.return_value += 2
        monitor.poll()
    assert len(monitor.samples) == 60
    assert monitor.peak == 0 and monitor.download == "0 B/s"
    assert format_rate(1_500_000_000) == "1.5 GB/s"
    monitor.shutdown()
    assert not monitor.running and not monitor.connected and not monitor.samples
    restored = NetworkMonitorController(path, reader)
    restored.restore()
    assert restored.running and not restored.samples
    restored.stop()
    restored.restore()
    assert not restored.running
    assert not NetworkMonitorController(path).enabled


@pytest.mark.parametrize(("sample", "elapsed"), [
    (Counters("en5", "Ethernet", 9000, 8000), 2),
    (Counters("en0", "Wi-Fi", 1, 8000), 2),
    (Counters("en0", "Wi-Fi", 9000, 1), 2),
    (WIFI, 0),
    (WIFI, 120),
])
def test_new_baseline_after_interruption(qt_app, tmp_path, sample, elapsed):
    monitor = NetworkMonitorController(tmp_path / "network.json")
    monitor.record(WIFI, 1)
    monitor.record(WIFI, 3)
    assert monitor.samples
    monitor.record(sample, 3 + elapsed)
    assert monitor.samples == []
    monitor.record(sample, 5 + elapsed)
    assert monitor.samples == [{"download": 0, "upload": 0}]


def test_disconnect_and_reconnect(qt_app, tmp_path):
    interface = Counters("en7", "en7", 3000, 300)
    reader = Mock(side_effect=[WIFI, None, interface, KeyError("en7"), interface, interface])
    monitor = NetworkMonitorController(tmp_path / "network.json", reader, Mock(side_effect=[1, 3, 5, 7]))
    monitor.start()
    monitor.poll()
    assert monitor.connection == "No active connection" and not monitor.connected
    monitor.poll()
    assert monitor.connection == "en7" and monitor.download == "—"
    monitor.poll()
    assert monitor.connection == "Network statistics unavailable"
    monitor.poll()
    assert not monitor.samples
    monitor.poll()
    assert monitor.upload == "0 B/s"
    monitor.stop()


def test_invalid_settings_and_write_failures(qt_app, tmp_path):
    path = tmp_path / "network.json"
    path.write_text('{"enabled": "yes"}')
    monitor = NetworkMonitorController(path)
    monitor.restore()
    assert not monitor.running and "load" in monitor.connection
    path.unlink()
    path.mkdir()
    monitor.start()
    assert not monitor.running and "save" in monitor.connection
    monitor.stop()
    assert not monitor.running and "save" in monitor.connection
