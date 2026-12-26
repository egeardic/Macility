"""Qt bridge for the lid automation window."""
import logging
import subprocess
from dataclasses import replace

from pybooklid import LidSensor, LidSensorError
from PySide6.QtCore import Property, QObject, QProcess, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from macility.core.permissions import (
    accessibility_settings_name,
    check_lock_permissions,
    request_accessibility_permission,
)

from .behavior import Settings, Trigger, load_settings, save_settings

logger = logging.getLogger(__name__)


class LidController(QObject):
    changed = Signal()
    settingsChanged = Signal()

    def __init__(self, path, sensor_factory=LidSensor, lock_screen=None,
                 permission_checker=None):
        super().__init__()
        self.path = path
        self.sensor_factory = sensor_factory
        self.lock_screen = lock_screen or self._lock_screen
        self.permission_checker = permission_checker or check_lock_permissions
        self.permissions = self.permission_checker(False)
        logger.info("Lock permissions: Automation=%s, Accessibility=%s",
                    self.permissions.automation, self.permissions.accessibility)
        self.permission_request = QProcess(self)
        self.permission_request.finished.connect(self._permission_request_finished)
        self.permission_request.errorOccurred.connect(self._permission_request_error)
        self.permission_request.stateChanged.connect(self.changed)
        self.sensor = None
        self.trigger = Trigger()
        self.angle_value = -1.0
        self.status_value = "Monitoring stopped"
        self.event_value = "No events yet"
        try:
            self.settings = load_settings(path)
        except (OSError, ValueError, TypeError) as error:
            self.settings = Settings()
            self.event_value = f"Settings could not be loaded: {error}"
            logger.warning("Could not load lid settings: %s", error)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)

    @Property(float, notify=changed)
    def angle(self):
        return self.angle_value

    @Property(str, notify=changed)
    def status(self):
        return self.status_value

    @Property(str, notify=changed)
    def lastEvent(self):
        return self.event_value

    @Property(bool, notify=changed)
    def running(self):
        return self.timer.isActive()

    @Property(bool, notify=changed)
    def armed(self):
        return self.trigger.armed

    @Property(bool, notify=changed)
    def permissionsReady(self):
        return self.permissions.ready

    @Property(str, notify=changed)
    def automationPermission(self):
        return self.permissions.automation

    @Property(str, notify=changed)
    def accessibilityPermission(self):
        if self.permissions.accessibility is None:
            return "Check unavailable"
        return "Allowed" if self.permissions.accessibility else "Permission required"

    @Property(str, constant=True)
    def accessibilitySettingsName(self):
        return accessibility_settings_name()

    @Property(bool, notify=changed)
    def requestingPermission(self):
        return self.permission_request.state() != QProcess.ProcessState.NotRunning

    def _refresh_permissions(self, start_target=False):
        previous = self.permissions
        self.permissions = self.permission_checker(start_target)
        if previous != self.permissions:
            logger.info("Lock permissions: Automation=%s, Accessibility=%s",
                        self.permissions.automation, self.permissions.accessibility)
            if previous.ready != self.permissions.ready:
                self.trigger = Trigger()
        self.changed.emit()

    @Slot()
    def refreshPermissions(self):
        self._refresh_permissions(True)

    @Slot()
    def checkPermissions(self):
        self._refresh_permissions(self.running)

    @Slot()
    def requestAutomation(self):
        if self.requestingPermission:
            return
        # Ask through the same AppleScript route as the lock command, with a
        # read-only query. No keystrokes or lock action are sent.
        self.permission_request.start(
            "/usr/bin/osascript",
            ["-e", 'tell application "System Events" to get name of first application process'],
        )
        self.changed.emit()

    def _permission_request_finished(self, exit_code, _exit_status):
        self._refresh_permissions(True)
        if exit_code:
            self.event_value = "Automation permission request did not succeed. Check System Settings."
        else:
            self.event_value = "Automation permission checked"
        self.changed.emit()

    def _permission_request_error(self, _error):
        self.event_value = "Could not request Automation permission"
        self.changed.emit()

    @Slot()
    def requestAccessibility(self):
        try:
            request_accessibility_permission()
        except (OSError, AttributeError) as error:
            self.event_value = f"Could not request Accessibility: {error}"
            logger.warning("%s", self.event_value)
        else:
            self._refresh_permissions(True)
            self.event_value = (
                "Accessibility is allowed" if self.permissions.accessibility else
                f"Allow the current Macility app in {self.accessibilitySettingsName}, then recheck."
            )
        self.changed.emit()

    @Slot()
    def openAccessibilitySettings(self):
        QDesktopServices.openUrl(QUrl(
            "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
        ))

    @Slot()
    def openAutomationSettings(self):
        QDesktopServices.openUrl(QUrl(
            "x-apple.systempreferences:com.apple.preference.security?Privacy_Automation"
        ))

    @Property(int, notify=settingsChanged)
    def threshold(self):
        return self.settings.threshold

    @Property(int, notify=settingsChanged)
    def hysteresis(self):
        return self.settings.hysteresis

    @Property(float, notify=settingsChanged)
    def interval(self):
        return self.settings.interval

    @Property(bool, notify=settingsChanged)
    def dryRun(self):
        return self.settings.dry_run

    @Slot(int, int, float, bool, result=bool)
    def configure(self, threshold, hysteresis, interval, dry_run):
        try:
            settings = Settings(threshold, hysteresis, interval, dry_run, self.settings.enabled)
            if settings == self.settings:
                return True
            save_settings(self.path, settings)
        except (ValueError, TypeError, OSError) as error:
            self.event_value = f"Could not save: {error}"
            logger.warning("Could not save lid settings: %s", error)
            self.settingsChanged.emit()
            self.changed.emit()
            return False
        previous = self.settings
        self.settings = settings
        if (settings.threshold, settings.hysteresis, settings.dry_run) != (
            previous.threshold, previous.hysteresis, previous.dry_run
        ):
            self.trigger = Trigger()
        if previous.dry_run and not settings.dry_run:
            self._refresh_permissions(True)
        if self.running and interval != previous.interval:
            self.timer.setInterval(round(interval * 1000))
        self.event_value = "Settings saved"
        logger.info("Lid settings updated")
        self.settingsChanged.emit()
        self.changed.emit()
        return True

    def _set_enabled(self, enabled):
        try:
            settings = replace(self.settings, enabled=enabled)
            save_settings(self.path, settings)
        except OSError as error:
            self.event_value = f"Could not save monitoring state: {error}"
            logger.warning("Could not save lid monitoring state: %s", error)
            self.changed.emit()
            return False
        self.settings = settings
        return True

    @Slot()
    def start(self):
        if not self.running and self._set_enabled(True):
            self.restore()

    @Slot()
    def stop(self):
        self._set_enabled(False)
        self.settings = replace(self.settings, enabled=False)
        self.shutdown()

    def restore(self):
        if self.settings.enabled and not self.running:
            self._refresh_permissions(True)
            logger.info("Lid monitoring started")
            self.timer.start(round(self.settings.interval * 1000))
            self.poll()

    def shutdown(self):
        if self.running:
            logger.info("Lid monitoring stopped")
        self.timer.stop()
        self._disconnect()
        self.trigger = Trigger()
        self.angle_value = -1.0
        self.status_value = "Monitoring stopped"
        self.changed.emit()

    def _disconnect(self):
        if self.sensor is not None:
            self.sensor.disconnect()
            self.sensor = None

    @Slot()
    def poll(self):
        if not self.running:
            return
        previous_status = self.status_value
        try:
            if self.sensor is None:
                self.sensor = self.sensor_factory()
            angle = self.sensor.read_angle()
            if angle is None or not 0 <= angle <= 180:
                raise ValueError("No valid angle reading")
        except (LidSensorError, OSError, ValueError, RuntimeError) as error:
            self._disconnect()
            self.trigger = Trigger()
            self.angle_value = -1.0
            self.status_value = f"Sensor unavailable: {error}"
            if self.status_value != previous_status:
                logger.warning("%s", self.status_value)
        else:
            self.angle_value = angle
            self.status_value = "Sensor connected"
            if self.status_value != previous_status:
                logger.info("Lid sensor connected")
            if not self.settings.dry_run and not self.permissions.ready:
                self.trigger = Trigger()
                self.event_value = "Locking paused: grant the required permissions"
            elif self.trigger.update(angle, self.settings):
                if self.settings.dry_run:
                    self.event_value = "Dry run: screen would lock"
                    logger.info("%s", self.event_value)
                else:
                    self._refresh_permissions(True)
                    if not self.permissions.ready:
                        self.event_value = "Locking paused: grant the required permissions"
                        self.changed.emit()
                        return
                    try:
                        self.lock_screen()
                    except subprocess.CalledProcessError as error:
                        details = error.stderr.decode(errors="replace").strip() if error.stderr else str(error)
                        self.event_value = f"Lock failed: {details}"
                        logger.warning("%s", self.event_value)
                    except (OSError, subprocess.SubprocessError) as error:
                        self.event_value = f"Lock failed: {error}"
                        logger.warning("%s", self.event_value)
                    else:
                        self.event_value = "Screen lock requested"
                        logger.info("%s", self.event_value)
        self.changed.emit()

    @staticmethod
    def _lock_screen():
        subprocess.run(
            ["osascript", "-e",
             'tell application "System Events" to keystroke "q" using {control down, command down}'],
            check=True, timeout=5, capture_output=True,
        )
