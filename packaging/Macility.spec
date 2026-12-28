# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
import tomllib

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

root = Path(SPECPATH).parent
project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
analysis = Analysis(
    [str(root / "scripts/release_entry.py")],
    pathex=[str(root / "src")],
    binaries=[],
    datas=collect_data_files("macility", includes=["**/*.qml", "assets/*.png"])
    + copy_metadata("macility")
    + [(str(root / "build/release/ThirdPartyNotices.txt"), ".")],
    hiddenimports=collect_submodules("macility.modules"),
    hookspath=[str(root / "packaging/hooks")],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="Macility",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
collection = COLLECT(
    exe, analysis.binaries, analysis.datas,
    strip=False, upx=False, name="Macility",
)
app = BUNDLE(
    collection,
    name="Macility.app",
    icon=str(root / "src/macility/assets/Macility.icns"),
    bundle_identifier="com.macility.app",
    version=project["version"],
    info_plist={
        "CFBundleName": "Macility",
        "CFBundleDisplayName": "Macility",
        "NSHighResolutionCapable": True,
        "NSAppleEventsUsageDescription": (
            "Macility uses System Events to lock your screen when the lid "
            "reaches your configured angle."
        ),
    },
)
