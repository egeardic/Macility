"""Read-only macOS hardware counters. Private SMC keys vary by chip."""
import ctypes as c
import struct

GIB = 1024**3


class SMCVersion(c.Structure):
    _fields_ = [("major", c.c_uint8), ("minor", c.c_uint8), ("build", c.c_uint8),
                ("reserved", c.c_uint8), ("release", c.c_uint16)]


class SMCLimit(c.Structure):
    _fields_ = [("version", c.c_uint16), ("length", c.c_uint16), ("cpu", c.c_uint32),
                ("gpu", c.c_uint32), ("memory", c.c_uint32)]


class SMCInfo(c.Structure):
    _fields_ = [("size", c.c_uint32), ("kind", c.c_uint32), ("attributes", c.c_uint8)]


class SMCData(c.Structure):
    _fields_ = [("key", c.c_uint32), ("version", SMCVersion), ("limit", SMCLimit),
                ("info", SMCInfo), ("result", c.c_uint8), ("status", c.c_uint8),
                ("command", c.c_uint8), ("index", c.c_uint32), ("data", c.c_uint8 * 32)]


def bind(library, name, result, *arguments):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = arguments
    return function


def temperature(kind, raw):
    if kind == b"flt " and len(raw) == 4:
        value = struct.unpack("<f", raw)[0]
    elif kind == b"sp78" and len(raw) == 2:
        value = int.from_bytes(raw, "big", signed=True) / 256
    else:
        return -1.0
    return value if 10 <= value <= 125 else -1.0


# Confirmed M1-family CPU and GPU sensor keys. Temperatures report the hottest
# available sensor, avoiding false averages when some clusters are power gated.
CPU_KEYS = ("Tp00", "Tp01", "Tp02", "Tp04", "Tp05", "Tp06", "Tp08", "Tp09",
            "Tp0A", "Tp0a", "Tp0b", "Tp0c", "Te00", "Te01", "Te02", "TC0D", "TC0P")
GPU_KEYS = ("Tg04", "Tg05", "Tg0D", "Tg0L", "TG0D", "TG0P")


class NativeMetrics:
    def __init__(self):
        self.connection = c.c_uint32()
        self.gpu_service = 0
        self.keys = {}
        io = c.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
        cf = c.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        libc = c.CDLL("/usr/lib/libSystem.B.dylib")
        pointer, uint, size, integer = c.c_void_p, c.c_uint32, c.c_size_t, c.c_int
        matching = bind(io, "IOServiceMatching", pointer, c.c_char_p)
        service = bind(io, "IOServiceGetMatchingService", uint, uint, pointer)
        self.release_service = bind(io, "IOObjectRelease", integer, uint)
        self.close_connection = bind(io, "IOServiceClose", integer, uint)
        open_service = bind(io, "IOServiceOpen", integer, uint, uint, uint, c.POINTER(uint))
        self.call = bind(io, "IOConnectCallStructMethod", integer, uint, uint, pointer,
                         size, pointer, c.POINTER(size))
        self.property = bind(io, "IORegistryEntryCreateCFProperty", pointer, uint,
                             pointer, pointer, uint)
        self.string = bind(cf, "CFStringCreateWithCString", pointer, pointer, c.c_char_p, uint)
        self.release = bind(cf, "CFRelease", None, pointer)
        self.dictionary_value = bind(cf, "CFDictionaryGetValue", pointer, pointer, pointer)
        self.number_value = bind(cf, "CFNumberGetValue", c.c_bool, pointer, integer, pointer)
        self.sysctl = bind(libc, "sysctlbyname", integer, c.c_char_p, pointer,
                           c.POINTER(size), pointer, size)
        self.gpu_service = service(0, matching(b"IOAccelerator"))
        smc = service(0, matching(b"AppleSMC"))
        if smc:
            task = uint.in_dll(libc, "mach_task_self_").value
            open_service(smc, task, 0, c.byref(self.connection))
            self.release_service(smc)
        if self.connection.value:
            for key in CPU_KEYS + GPU_KEYS:
                info = self.request(SMCData(key=int.from_bytes(key.encode(), "big"), command=9))
                if info and 0 < info.info.size <= 32:
                    self.keys[key] = (info.info.size, info.info.kind.to_bytes(4, "big"))

    def request(self, data):
        output = SMCData()
        size = c.c_size_t(c.sizeof(output))
        result = self.call(self.connection, 2, c.byref(data), c.sizeof(data),
                           c.byref(output), c.byref(size))
        return output if result == 0 and output.result == 0 else None

    def hottest(self, keys):
        values = [-1.0]
        for key in keys:
            if key in self.keys:
                size, kind = self.keys[key]
                data = SMCData(key=int.from_bytes(key.encode(), "big"), command=5)
                data.info.size = size
                output = self.request(data)
                if output:
                    values.append(temperature(kind, bytes(output.data[:size])))
        return max(values)

    def gpu_statistics(self):
        """Utilization percentage, in-use bytes and allocated bytes (converted to GiB)."""
        unavailable = (-1.0, -1.0, -1.0)
        if not self.gpu_service:
            return unavailable
        key = self.string(None, b"PerformanceStatistics", 0x08000100)
        stats = self.property(self.gpu_service, key, None, 0)
        self.release(key)
        if not stats:
            return unavailable
        try:
            usage = self.statistic(stats, b"Device Utilization %")
            used = self.statistic(stats, b"In use system memory")
            allocated = self.statistic(stats, b"Alloc system memory")
            return (min(100.0, usage), used / GIB if used >= 0 else -1.0,
                    allocated / GIB if allocated >= 0 else -1.0)
        finally:
            self.release(stats)

    def statistic(self, stats, name):
        key = self.string(None, name, 0x08000100)
        number = self.dictionary_value(stats, key)
        self.release(key)
        value = c.c_double()
        if number and self.number_value(number, 13, c.byref(value)):
            return max(0.0, value.value)
        return -1.0

    def memory_pressure(self):
        value = c.c_int()
        size = c.c_size_t(c.sizeof(value))
        result = self.sysctl(b"kern.memorystatus_vm_pressure_level", c.byref(value),
                             c.byref(size), None, 0)
        if result != 0:
            return "Unavailable"
        return {1: "Normal", 2: "Warning", 4: "Critical"}.get(value.value, "Unavailable")

    def close(self):
        if self.connection.value:
            self.close_connection(self.connection)
            self.connection.value = 0
        if self.gpu_service:
            self.release_service(self.gpu_service)
            self.gpu_service = 0
