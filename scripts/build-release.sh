#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

.venv/bin/python scripts/release_notices.py build/release/ThirdPartyNotices.txt
.venv/bin/python -m PyInstaller --noconfirm --clean \
    --distpath dist/release --workpath build/release packaging/Macility.spec
.venv/bin/python scripts/release_notices.py --check \
    dist/release/Macility.app/Contents/Resources/ThirdPartyNotices.txt
codesign --verify --deep --strict dist/release/Macility.app
QT_QPA_PLATFORM=offscreen dist/release/Macility.app/Contents/MacOS/Macility --smoke-test
version=$(.venv/bin/python -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')
archive="dist/release/Macility-$version-$(uname -m).zip"
ditto -c -k --sequesterRsrc --keepParent dist/release/Macility.app "$archive"
printf 'Release archive: %s\n' "$archive"
