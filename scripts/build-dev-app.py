#!/usr/bin/env python3
"""Create a macOS development app that launches the current source tree."""

import json
import plistlib
import shutil
import subprocess
import sysconfig
import tomllib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
python = root / ".venv/bin/python"
if not python.is_file():
    raise SystemExit("Create the project virtual environment first. See README.md.")

bundle = root / "dist/Macility.app"
contents = bundle / "Contents"
executables = contents / "MacOS"
executables.mkdir(parents=True, exist_ok=True)
resources = contents / "Resources"
resources.mkdir(exist_ok=True)
shutil.copyfile(root / "src/macility/assets/Macility.icns", resources / "Macility.icns")

info = {
    "CFBundleName": "Macility",
    "CFBundleDisplayName": "Macility",
    "CFBundleIdentifier": "com.macility.dev",
    "CFBundlePackageType": "APPL",
    "CFBundleExecutable": "Macility",
    "CFBundleIconFile": "Macility.icns",
    "CFBundleShortVersionString": project["version"],
    "CFBundleVersion": project["version"],
    "NSHighResolutionCapable": True,
    "NSAppleEventsUsageDescription": "Macility uses System Events to lock your screen when the lid reaches your configured angle.",
}
with (contents / "Info.plist").open("wb") as file:
    plistlib.dump(info, file)

launcher = executables / "Macility"

# Embed Python in the bundle executable to retain the application's macOS identity
# throughout its lifetime, including when the Qt event loop exits.
source = f"""
#include <Python.h>
#include <stdio.h>
#include <unistd.h>

int main(int argc, char **argv) {{
    if (chdir({json.dumps(str(root), ensure_ascii=False)}) != 0) {{
        perror("Macility setup");
        return 1;
    }}
    PyConfig config;
    PyConfig_InitPythonConfig(&config);
    config.parse_argv = 0;
    PyStatus status = PyConfig_SetBytesArgv(&config, argc, argv);
    if (!PyStatus_Exception(status))
        status = PyConfig_SetBytesString(&config, &config.executable,
            {json.dumps(str(python), ensure_ascii=False)});
    if (!PyStatus_Exception(status))
        status = PyConfig_SetBytesString(&config, &config.pythonpath_env,
            {json.dumps(str(root / 'src'), ensure_ascii=False)});
    if (!PyStatus_Exception(status))
        status = PyConfig_SetString(&config, &config.run_module, L"macility");
    if (!PyStatus_Exception(status))
        status = Py_InitializeFromConfig(&config);
    PyConfig_Clear(&config);
    if (PyStatus_Exception(status))
        Py_ExitStatusException(status);
    return Py_RunMain();
}}
"""
temporary = executables / "Macility.new"
include = sysconfig.get_path("include")
library = Path(sysconfig.get_config_var("LIBPL"))
python_library = f"python{sysconfig.get_python_version()}"
subprocess.run(
    ["/usr/bin/clang", "-I", include, "-x", "c", "-", "-L", str(library),
     f"-l{python_library}", "-o", str(temporary)],
    input=source, text=True, check=True,
)
temporary.replace(launcher)
subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(bundle)], check=True)
bundle.touch()
print(bundle)
