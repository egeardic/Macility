import ctypes as c
import struct
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from macility.modules.system_monitor import native


@pytest.mark.parametrize("kind,raw,expected", [
    (b"flt ", struct.pack("<f", 45.5), 45.5),
    (b"sp78", b"\x32\x80", 50.5),
    (b"flt ", struct.pack("<f", 0), -1),
    (b"sp78", b"\x7f\x00", -1),
    (b"flt ", b"", -1),
    (b"sp78", b"", -1),
    (b"none", b"", -1),
])
def test_temperature(kind, raw, expected):
    assert native.temperature(kind, raw) == expected


@pytest.fixture
def hardware(monkeypatch):
    io = SimpleNamespace(**{name: Mock() for name in (
        "IOServiceMatching", "IOServiceGetMatchingService", "IOObjectRelease", "IOServiceClose",
        "IOServiceOpen", "IOConnectCallStructMethod", "IORegistryEntryCreateCFProperty",
    )})
    cf = SimpleNamespace(**{name: Mock() for name in (
        "CFStringCreateWithCString", "CFRelease", "CFDictionaryGetValue", "CFNumberGetValue",
    )})
    libc = SimpleNamespace(sysctlbyname=Mock())
    libraries = iter((io, cf, libc))
    monkeypatch.setattr(native.c, "CDLL", lambda _: next(libraries))
    monkeypatch.setattr(native.c.c_uint32, "in_dll", lambda *_: c.c_uint32(123))
    io.IOServiceMatching.side_effect = [1, 2]
    io.IOServiceGetMatchingService.side_effect = [11, 12]

    def open_service(_service, _task, _kind, connection):
        connection._obj.value = 42
        return 0

    def call(_connection, _selector, data, _input_size, output, _output_size):
        request = data._obj
        response = output._obj
        key = request.key.to_bytes(4, "big").decode()
        if key == "Tp00":
            response.info.size = 4
            response.info.kind = int.from_bytes(b"flt ", "big")
            response.data[:4] = struct.pack("<f", 52)
            return 0
        if key == "Tp01":
            response.info.size = 33
            return 0
        if key == "Tp02":
            response.info.size = 0
            return 0
        if key == "Tp04":
            response.result = 1
            return 0
        return 1

    io.IOServiceOpen.side_effect = open_service
    io.IOConnectCallStructMethod.side_effect = call
    cf.CFStringCreateWithCString.return_value = 10
    io.IORegistryEntryCreateCFProperty.return_value = 20
    cf.CFDictionaryGetValue.return_value = 30

    def get_number(_number, _kind, value):
        value._obj.value = 25
        return True

    def sysctl(_name, value, _size, _new, _new_size):
        value._obj.value = 1
        return 0

    cf.CFNumberGetValue.side_effect = get_number
    libc.sysctlbyname.side_effect = sysctl
    return io, cf, libc


def test_native_metrics(hardware):
    io, cf, libc = hardware
    metrics = native.NativeMetrics()
    assert metrics.keys == {"Tp00": (4, b"flt ")}
    assert metrics.hottest(native.CPU_KEYS) == 52
    assert metrics.hottest(native.GPU_KEYS) == -1
    assert metrics.gpu_statistics() == (25, 25 / native.GIB, 25 / native.GIB)
    assert metrics.memory_pressure() == "Normal"
    io.IOConnectCallStructMethod.side_effect = None
    io.IOConnectCallStructMethod.return_value = 1
    assert metrics.hottest(native.CPU_KEYS) == -1
    cf.CFNumberGetValue.side_effect = None
    cf.CFNumberGetValue.return_value = False
    assert metrics.gpu_statistics() == (-1, -1, -1)
    cf.CFDictionaryGetValue.return_value = 0
    assert metrics.gpu_statistics() == (-1, -1, -1)
    io.IORegistryEntryCreateCFProperty.return_value = 0
    assert metrics.gpu_statistics() == (-1, -1, -1)
    libc.sysctlbyname.side_effect = None
    libc.sysctlbyname.return_value = -1
    assert metrics.memory_pressure() == "Unavailable"
    metrics.close()
    metrics.close()
    assert metrics.gpu_statistics() == (-1, -1, -1)
    io.IOServiceClose.assert_called_once()
    assert io.IOObjectRelease.call_count == 2


def test_unsupported_hardware(hardware):
    io, _, _ = hardware
    io.IOServiceGetMatchingService.side_effect = [0, 0]
    metrics = native.NativeMetrics()
    assert not metrics.keys
    assert metrics.gpu_statistics() == (-1, -1, -1)
    assert metrics.hottest(native.CPU_KEYS) == -1
    metrics.close()
    io.IOServiceClose.assert_not_called()
