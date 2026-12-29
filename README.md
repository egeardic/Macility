<p align="center">
  <img src="src/macility/assets/logo.png" alt="Macility logo" width="144">
</p>

<h1 align="center">Macility</h1>

<p align="center">
  Your Mac utilities, in one place.<br>
  Local-first, modular and built to stay out of your way.
</p>

<p align="center">
  <a href="https://github.com/egeardic/Macility/releases">Download</a> ·
  <a href="#features">Features</a> ·
  <a href="#installation">Installation</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="#documentation">Documentation</a>
</p>

Macility brings independent macOS utilities together in a single app. Enable the tools you need, configure them individually, and access them from the menu bar. Disabled tools do not run background services.

Macility is currently in early development, with Lid Automation, System Monitor, Battery Monitor and Network Monitor available. The catalogue also shows upcoming tools so you can see what is planned.

## Features

### Lid Automation

Lock your MacBook automatically when its lid reaches a configurable angle.

- Live lid angle readings on compatible MacBook models.
- Adjustable lock threshold, re-arm hysteresis and sensor polling interval.
- Dry-run mode to preview locking behavior.
- Permission checks before real locking is enabled.
- Independent monitoring controls and saved preferences.

### System Monitor

- Overall and per-core CPU usage, live charts and detailed memory pressure and swap statistics.
- GPU utilization, model, core count and memory accounting where available.
- CPU and GPU temperatures on supported Macs.
- Customizable dashboard cards, menu bar metrics, refresh interval and independent monitoring controls.

### Battery Monitor

- Live charge percentage and charging status for the built-in battery.
- Estimated time remaining or time to full when macOS provides it.
- Top five apps by recent estimated power use, with battery-saving suggestions.
- Low Power Mode controls for the battery profile.
- Independent monitoring that remembers your preference across launches.

### Network Monitor

- Primary connection name and interface, with live download and upload speeds.
- A two-minute chart with separate lines for incoming and outgoing traffic.
- Local measurements from macOS counters, with no speed test or external requests.

### Made for everyday use

- **Menu bar access** — open settings, toggle installed utilities and quit Macility.
- **Personalized appearance** — follow the macOS theme or select light or dark mode.
- **Launch at login** — optionally start Macility in the background.
- **Local-first** — preferences and diagnostics stay on your Mac. No account or telemetry.
- **Updates** — check for new releases directly from Settings.

## Installation

### Download the app

The first standalone release is being prepared. Once available, download the ZIP for your Mac from [GitHub Releases](https://github.com/egeardic/Macility/releases).

1. Extract the ZIP file.
2. Move `Macility.app` to your Applications folder.
3. Open Macility from Finder or Spotlight.
4. Choose a utility from the catalogue and enable it when you are ready.

The initial release targets Apple silicon. Support for individual hardware features depends on your Mac model. Check the release notes for supported architectures and macOS versions.

### Run from source

For the current development preview, install Python 3.12 on macOS and run:

```sh
git clone https://github.com/egeardic/Macility.git
cd Macility
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
./scripts/run-dev.sh
```

To create a Finder-launchable development app, install the macOS Command Line Tools and follow the [development guide](docs/development.md).

## Getting started

Open **Lid Automation** and turn on monitoring. Start in dry-run mode, choose your preferred lid angle and test the trigger before enabling real locking. macOS requires Automation and Accessibility permission to lock the screen.

Closing the settings window keeps enabled tools running in the menu bar. Choose **Quit Macility** to stop the app and its services. Enable **Open at login** in Settings if you want it to launch automatically.

See the [user guide](docs/user-guide.md) for setup, permissions and troubleshooting.

### Updating Macility

Open **Settings → Software Updates → Check for Updates**. When a compatible new release is available, select **Install Update** to download, verify, replace and relaunch Macility automatically. Your local settings and preferences are preserved.

## Roadmap

| Tool | Planned functionality | Status |
| --- | --- | --- |
| Lid Automation | Lid angle monitoring and configurable screen locking | Available in preview |
| System Monitor | CPU, memory, GPU and temperature metrics | Available in preview |
| Battery Monitor | Charge, app energy use and Low Power Mode | Available in preview |
| Network Monitor | Primary connection and live upload and download speeds | Available in preview |
| Display Tools | Brightness and display automation | Planned |
| Clipboard | Local clipboard history, search and pinning | Planned |
| Window Manager | Window positioning, shortcuts and layouts | Planned |
| Command Bar | App launcher and quick actions | Planned |
| Quick Toggles | Frequently used macOS shortcuts | Planned |
| Audio Manager | Input, output and volume controls | Planned |
| Device Manager | Bluetooth and connected peripherals | Planned |

## Documentation

- [User guide](docs/user-guide.md) — configure Lid Automation, manage permissions and troubleshoot.
- [Development guide](docs/development.md) — run from source, test and build the app.
- [Module development](docs/modules.md) — create an independent utility.
- [Changelog](CHANGELOG.md) — follow changes across versions.

Suggestions, bug reports and contributions are welcome through [GitHub Issues](https://github.com/egeardic/Macility/issues) and pull requests. Please read the license before reusing or contributing code.

## License

Macility is source-available under the [PolyForm Noncommercial License 1.0.0](LICENSE). You may use, study, modify and share the software for purposes permitted by the license. Commercial use outside those terms requires separate permission from the copyright holder.

Third-party dependencies remain subject to their own licenses.
