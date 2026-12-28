# Development guide

Macility uses Python, PySide6 and Qt Quick (QML) with native macOS APIs for hardware and system integration. The native variable-width menu bar item uses AppKit through PyObjC Cocoa bindings, with the Qt menu actions as the shared action model. Python 3.12 is recommended for development.

## Start developing

Install Python 3.12, then from the repository checkout run:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
./scripts/run-dev.sh
```

The app launches directly from the source tree. Restart it after making changes.

### Development application bundle

With the macOS Command Line Tools installed, build a Finder-launchable bundle:

```sh
.venv/bin/python scripts/build-dev-app.py
open dist/Macility.app
```

The development bundle launches the source tree using the project's virtual environment. Keep the checkout and environment at their existing paths. If you move them, recreate or repair the environment and rebuild the bundle. If login startup was enabled before the move, turn it off and on again to update its path.

Routine source changes only require an app restart. Rebuilding the ad-hoc signed bundle may require granting macOS permissions again. See the [user guide](user-guide.md#enable-real-locking).

## Tests and checks

Before submitting changes, run:

```sh
.venv/bin/ruff check src tests scripts
.venv/bin/python -m pytest
```

The entire Python application must maintain 100% statement and branch coverage. The test suite includes the core, module lifecycle, native API test doubles and QML interactions. Hardware-dependent functionality should also be verified on a supported Mac.

To add a utility, follow the [module lifecycle contract](modules.md). Each utility owns its settings, view and background services, and disabled modules must avoid polling.

## Standalone release builds

Install the release dependencies and run the packaging script:

```sh
.venv/bin/python -m pip install -e '.[dev,release]' 'PySide6-Essentials==6.12.1'
./scripts/build-release.sh
sh scripts/qt-sources.sh
```

Macility uses PySide6-Essentials for its Qt runtime. The release-specific QML hook in `packaging/hooks/hook-PySide6.QtQml.py` retains the QML families, macOS control style and fallbacks needed by the current interface. When adding a module that imports extra Qt components, update the hook and dependencies as needed, then rebuild and smoke-test the frozen application. A fresh release environment avoids installing unused Qt add-ons.

PyInstaller creates `dist/release/Macility.app` with the Python runtime and Qt dependencies. The build script verifies the local signature, runs a headless QML-loading smoke test without starting monitoring, and creates `Macility-<version>-<architecture>.zip`.

GitHub Actions runs lint and tests on pushes and pull requests. The release build workflow runs on request or for version tags and uploads the ZIP as a workflow artifact. Once a release is verified and published, its ZIP must be attached to the corresponding GitHub Release so the update checker can find it. Version tags use the format `v0.1.7`.

The release script generates `Contents/Resources/ThirdPartyNotices.txt` from the interpreter, installed wheels and [bundled notices](../packaging/licenses/). It compares the packaged file byte for byte before archiving.

### Qt sources and notices

The ARM64 audit covered Qt Base (Core, GUI, Widgets, Network, DBus and OpenGL), Qt Declarative (QML, Quick, Controls and Labs), SVG, Image Formats and the PySide/Shiboken bindings. The [Qt notices](../packaging/licenses/Qt-6.12.1.txt) include optional components from those modules. To update them, inspect the actual frameworks and plugins under `Contents/Frameworks/PySide6/Qt`, review each source module's `qt_attribution.json` entries and preserve their copyright and license texts. Update the version check, release dependency, source paths and checksums together.

The source script checks the five upstream archives against [Qt's SHA-256 values](../packaging/licenses/Qt-6.12.1-SHA256SUMS) in `dist/qt-sources/`. The workflow stores them in the separate `Macility-Qt-sources` artifact. Attach that ZIP alongside the app ZIP on the matching public release and verify both downloads. Retain any patches and build instructions needed for the distributed libraries. See [Qt's LGPL guidance](https://www.qt.io/development/open-source-lgpl-obligations).

Local builds use ad-hoc signing. For public Developer ID builds, check for a valid Developer ID Application identity with `security find-identity -v -p codesigning`. Sign the app and nested code with the hardened runtime and a secure timestamp, submit the archive with `notarytool`, staple the accepted ticket to the app, then recreate and verify the ZIP. See [Apple's notarization guide](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).

Increment the patch version in `pyproject.toml` when preparing each commit. Keep the current version during uncommitted iterations, accumulate changes under Unreleased in [CHANGELOG.md](../CHANGELOG.md), and assign that entry the new version at commit time.
