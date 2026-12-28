"""Assemble notices from the release interpreter and its installed distributions."""

import argparse
import sysconfig
from importlib.metadata import distribution, version
from pathlib import Path
from platform import python_version

LICENSES = Path(__file__).resolve().parents[1] / "packaging" / "licenses"


def read_notice(path):
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError(f"Empty license file: {path}")
    return text


def wheel_notice(package, filename):
    dist = distribution(package)
    for entry in dist.files or ():
        if entry.name == filename and entry.parts[0].endswith(".dist-info"):
            return read_notice(dist.locate_file(entry))
    raise FileNotFoundError(f"{package} {dist.version} is missing {filename}")


def notices():
    qt = version("PySide6-Essentials")
    if qt != "6.12.1" or version("shiboken6") != qt:
        raise ValueError("Review the Qt notices and source checksums for this release environment")
    sections = [
        (
            "Macility third-party notices\n\n"
            "The following components retain their own licenses. Macility's license "
            "applies to Macility's own work."
        ),
        f"Python {python_version()}\n\n"
        + read_notice(Path(sysconfig.get_path("stdlib")) / "LICENSE.txt"),
        f"PyObjC Core {version('pyobjc-core')} and Cocoa {version('pyobjc-framework-Cocoa')}\n\n"
        + wheel_notice("pyobjc-framework-Cocoa", "LICENSE.txt"),
        f"PyBookLid {version('pybooklid')}\n\n" + wheel_notice("pybooklid", "LICENSE.md"),
        f"hidapi {version('hidapi')} (BSD option)\n\n" + wheel_notice("hidapi", "LICENSE-bsd.txt"),
        f"psutil {version('psutil')}\n\n" + wheel_notice("psutil", "LICENSE"),
        f"PyInstaller {version('pyinstaller')} bootloader\n\n"
        + wheel_notice("pyinstaller", "COPYING.txt"),
        (
            f"Qt and PySide6 Essentials {qt}, Shiboken6 {version('shiboken6')}\n\n"
            "Copyright (C) The Qt Company Ltd. and other contributors.\n"
            "Macility uses these shared libraries under the GNU Lesser General Public "
            "License version 3. The following texts include the GNU General Public "
            "License version 3 incorporated by that license.\n"
            "https://www.qt.io/licensing/\n"
            "Source archives and SHA-256 checksums for the Qt modules and bindings\n"
            "https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/\n"
            "https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/\n"
            + read_notice(LICENSES / "Qt-6.12.1-SHA256SUMS")
        ),
        read_notice(LICENSES / "Qt-6.12.1.txt"),
        read_notice(LICENSES / "LGPL-3.0.txt"),
        read_notice(LICENSES / "GPL-3.0.txt"),
    ]
    return "\n\n".join(sections).encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = notices()
    if args.check:
        if not args.path.is_file() or args.path.read_bytes() != expected:
            raise SystemExit(f"Missing or incorrect third-party notices: {args.path}")
    else:
        args.path.parent.mkdir(parents=True, exist_ok=True)
        args.path.write_bytes(expected)
