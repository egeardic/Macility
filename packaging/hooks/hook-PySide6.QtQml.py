"""Collect QML runtime files used by Macility's macOS interface."""
from pathlib import Path

from PyInstaller.utils.hooks.qt import add_qt6_dependencies, pyside6_library_info

# Keep the shared Qt Quick runtime, layouts, templates, effects, native macOS
# controls, their Basic/Fusion fallbacks and shared iOS implementations.
# Expand the families or restore entries when a module needs more imports.
QML_FAMILIES = {"Qt", "QtCore", "QtNetwork", "QtQml", "QtQuick"}

UNUSED_QML = tuple(map(Path, (
    "QtQuick/Controls/FluentWinUI3",
    "QtQuick/Controls/Imagine",
    "QtQuick/Controls/Material",
    "QtQuick/Controls/Universal",
    "QtQuick/Controls/designer",
    "QtQuick/Dialogs",
    "QtQuick/LocalStorage",
    "QtQuick/Particles",
    "QtQuick/Pdf",
    "QtQuick/Scene2D",
    "QtQuick/Scene3D",
    "QtQuick/Timeline",
    "QtQuick/VectorImage",
    "QtQuick/VirtualKeyboard",
    "QtQuick/tooling",
    "QtQml/DesignSupport",
    "QtQml/XmlListModel",
)))

hiddenimports, binaries, datas = add_qt6_dependencies(__file__)
qml_binaries, qml_datas = pyside6_library_info.collect_qtqml_files()
qml_root = Path(pyside6_library_info.location["QmlImportsPath"]).resolve()


def used_qml(entry):
    relative = Path(entry[0]).resolve().relative_to(qml_root)
    return relative.parts[0] in QML_FAMILIES and not any(
        relative.is_relative_to(module) for module in UNUSED_QML
    )


# Filter before PyInstaller analyzes the plugins' framework dependencies.
# QML debugging plugins are unnecessary in a standalone release.
binaries = [entry for entry in binaries if Path(entry[1]).name != "qmltooling"]
binaries += [entry for entry in qml_binaries if used_qml(entry)]
datas += [entry for entry in qml_datas if used_qml(entry)]
