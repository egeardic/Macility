# Changelog

## Unreleased

- Add Network Monitor with the primary connection, live download and upload rates, and two minutes of local traffic history.

- Bundle third-party notices in the macOS app and verify their contents before packaging the ZIP.
- Prepare the Qt 6.12.1 sources as a separate release artifact and check all five archives against upstream checksums.

## 0.1.15 (2026-12-26)

- Add Battery Monitor with live charge percentage, charging status, macOS time estimates and independent monitoring controls.
- Rank apps by recent estimated power, suggest ways to save battery and control Low Power Mode on battery with macOS approval.
- Add icons to Lid Automation, System Monitor and Battery Monitor, a Low Power Mode switch and color-coded charge and app power bars.
- Rename the Lid Automation event label property to avoid shadowing Qt's event handler.

## 0.1.14 (2026-12-22)

- Synchronize the dashboard drag-and-drop animation test with Qt layout and animation completion for reliable CI verification.

## 0.1.13 (unreleased)

- Add live CPU, memory, GPU and temperature history, per-core CPU usage, memory pressure and detailed memory and swap readings.
- Read GPU utilization and CPU/GPU temperatures using read-only macOS hardware interfaces where supported.
- Customize dashboard cards and display selected live statistics in the menu bar.
- Align dashboard card heights within each row and add segmented fullness gauges with current low, medium or high indicators.
- Show enabled modules in the Active Tools sidebar and menu bar dropdown, updating both when modules start or stop.
- Reorder System Monitor dashboard cards by dragging their handles, animate surrounding cards into their prospective positions, and save the arrangement across launches.
- Use a native variable-width macOS status item so live menu bar metrics remain readable at their normal text size, and run as a menu bar accessory to address full-screen Space menu access on macOS 27.

## 0.1.12 (2026-12-21)

- Add System Monitor with live CPU and memory usage, GPU information and an independent refresh interval.
- Reduce standalone release size by using PySide6-Essentials and excluding unused QML packages.

## 0.1.11 (unreleased)

- Show the release download size and installation download progress.

## 0.1.10 (unreleased)

- Install compatible release updates in-app and restart automatically.

## 0.1.9 (unreleased)

- Show when the most recent update check completed and distinguish failed attempts from successful checks.

## 0.1.8 (unreleased)

- Correct GitHub update-check rate-limit handling on PySide6 and verify the update download state in the settings UI.

## 0.1.7 (unreleased)

- Check for published updates in Settings, show release notes and download the matching macOS build from GitHub.
- Adopt the PolyForm Noncommercial License 1.0.0 and reorganize the README and user documentation.

## 0.1.6 (unreleased)

- Replace the Macility logo with the updated light-background artwork.

## 0.1.5 (unreleased)

- Add the Macility logo to the README, application sidebar, menu bar and macOS app bundles.

## 0.1.4 (unreleased)

- Use the current macOS name for the Accessibility permission pane and explain stale grants.

## 0.1.3 (unreleased)

- Request Accessibility permission for the currently running Macility process.

## 0.1.2 (unreleased)

- Correct the permission preflight for the System Events keystroke command.
- Wait for System Events to finish starting and report Accessibility independently.

## 0.1.1 (unreleased)

- Use equal-width cards in the two-column tool catalogue.

## 0.1.0 (unreleased)

- Modular macOS application with an independent Lid Automation controller.
- Live lid angle, automatic settings persistence, permission preflight, dry run,
  and configurable locking behavior.
- Menu bar monitoring and optional login startup.
- Category-based tool catalogue with planned features identified.
- System, light and dark appearance settings and rotating local diagnostics.
- Automated coverage and lint checks, plus development and release build scripts.

Hardware locking and login startup still require verification on supported Macs.
