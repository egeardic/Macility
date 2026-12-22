# Adding a module

Each utility lives in its own package under `src/macility/modules/`. The core
discovers these packages at startup. A module exports a `MODULE` definition
from its package initializer, with a unique identifier, display name, category,
QML settings view path and controller factory.

The factory accepts a path to its independent JSON settings file and returns a
Qt QObject controller. The controller implements the following lifecycle:

- `start()` enables the module and persists the user's preference.
- `stop()` disables the module, stops its services and persists that preference.
- `restore()` restores the saved preference at application startup.
- `shutdown()` ends services without changing the saved preference.
- `running` reports the active state, and `changed` signals state changes.

The controller owns the module's resources. A disabled module performs no
background polling. Its QML view takes a required `controller` property
and is loaded dynamically by the shared settings window.

Put module logic and tests under their corresponding directories. The entire
Python application package must retain 100% statement and branch coverage.
Use sensor and native API test doubles for automated tests, then verify hardware
behavior on supported Macs.

A controller may optionally expose a `menuBarText` string property, updated through
its `changed` signal, to display live text in the shared macOS menu bar. Return
an empty string when no statistic should be shown. The core combines the text
from enabled modules and restores the standard icon when all strings are empty.
