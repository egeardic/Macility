"""macOS permission preflight for the System Events screen-lock action."""
import ctypes
import platform
import subprocess
import time
from dataclasses import dataclass

APPLICATION_SERVICES = "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
CORE_SERVICES = "/System/Library/Frameworks/CoreServices.framework/CoreServices"
CORE_FOUNDATION = "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"
SYSTEM_EVENTS = b"com.apple.systemevents"
SYSTEM_EVENTS_APP = "/System/Library/CoreServices/System Events.app"


def accessibility_settings_name():
    version = platform.mac_ver()[0].split(".")
    if version[:2] in (["27", "0"], ["27", "1"], ["27", "2"]):
        return "Device Control and Data Access"
    return "Accessibility"


class AppleEventDescriptor(ctypes.Structure):
    # The Apple Event Manager headers use two-byte structure packing.
    _pack_ = 2
    _fields_ = [
        ("descriptor_type", ctypes.c_uint32),
        ("data_handle", ctypes.c_void_p),
    ]


@dataclass(frozen=True)
class LockPermissions:
    automation: str
    accessibility: bool | None

    @property
    def ready(self):
        return self.automation == "Allowed" and self.accessibility is True


def automation_status():
    services = ctypes.CDLL(CORE_SERVICES)
    create = services.AECreateDesc
    create.argtypes = [
        ctypes.c_uint32, ctypes.c_char_p, ctypes.c_long,
        ctypes.POINTER(AppleEventDescriptor),
    ]
    create.restype = ctypes.c_int16
    dispose = services.AEDisposeDesc
    dispose.argtypes = [ctypes.POINTER(AppleEventDescriptor)]
    dispose.restype = ctypes.c_int16
    determine = services.AEDeterminePermissionToAutomateTarget
    determine.argtypes = [
        ctypes.POINTER(AppleEventDescriptor), ctypes.c_uint32,
        ctypes.c_uint32, ctypes.c_ubyte,
    ]
    determine.restype = ctypes.c_int32
    descriptor = AppleEventDescriptor()
    result = create(int.from_bytes(b"bund"), SYSTEM_EVENTS, len(SYSTEM_EVENTS),
                    ctypes.byref(descriptor))
    if result:
        return result
    try:
        # System Events' keystroke command is the precise event the lock uses.
        return determine(ctypes.byref(descriptor), int.from_bytes(b"prcs"),
                         int.from_bytes(b"kprs"), False)
    finally:
        dispose(ctypes.byref(descriptor))


def request_accessibility_permission():
    """Request trust for the current app without performing any input action."""
    services = ctypes.CDLL(APPLICATION_SERVICES)
    foundation = ctypes.CDLL(CORE_FOUNDATION)
    key = ctypes.c_void_p.in_dll(services, "kAXTrustedCheckOptionPrompt")
    value = ctypes.c_void_p.in_dll(foundation, "kCFBooleanTrue")
    create = foundation.CFDictionaryCreate
    create.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_void_p), ctypes.c_long,
        ctypes.c_void_p, ctypes.c_void_p,
    ]
    create.restype = ctypes.c_void_p
    release = foundation.CFRelease
    release.argtypes = [ctypes.c_void_p]
    release.restype = None
    request = services.AXIsProcessTrustedWithOptions
    request.argtypes = [ctypes.c_void_p]
    request.restype = ctypes.c_ubyte
    options = create(None, ctypes.byref(key), ctypes.byref(value), 1, None, None)
    if not options:
        raise OSError("Could not prepare the Accessibility permission request")
    try:
        return bool(request(options))
    finally:
        release(options)


def check_lock_permissions(start_target=False):
    try:
        accessibility = ctypes.CDLL(APPLICATION_SERVICES).AXIsProcessTrusted
        accessibility.argtypes = []
        accessibility.restype = ctypes.c_ubyte
        trusted = bool(accessibility())
    except (OSError, AttributeError):
        trusted = None

    try:
        status = automation_status()
        if status == -600 and start_target:
            # Launch Services returns before System Events is necessarily ready
            # to receive Apple events. Wait briefly for its registration.
            subprocess.run(
                ["/usr/bin/open", "-g", "-j", "-a", SYSTEM_EVENTS_APP],
                check=True, timeout=5, capture_output=True,
            )
            for _ in range(10):
                status = automation_status()
                if status != -600:
                    break
                time.sleep(0.1)
    except (OSError, AttributeError, subprocess.SubprocessError) as error:
        return LockPermissions(f"Check unavailable: {error}", trusted)
    description = {
        0: "Allowed",
        -1743: "Denied",
        -1744: "Permission required",
        -600: "System Events is not running",
    }.get(status, f"Check unavailable ({status})")
    return LockPermissions(description, trusted)
