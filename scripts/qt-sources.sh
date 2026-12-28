#!/bin/sh
# Stage the upstream sources alongside the binary release, outside the app ZIP.
set -eu
cd "$(dirname "$0")/.."
manifest=packaging/licenses/Qt-6.12.1-SHA256SUMS
mkdir -p dist/qt-sources
cp "$manifest" dist/qt-sources/SHA256SUMS
cd dist/qt-sources
while read -r digest archive; do
    case "$archive" in
        pyside-setup-*) directory=QtForPython/pyside6/PySide6-6.12.1-src ;;
        qt*) directory=qt/6.12/6.12.1/submodules ;;
        *) exit 1 ;;
    esac
    if [ ! -f "$archive" ]; then
        curl -fsSL --retry 3 "https://download.qt.io/official_releases/$directory/$archive" \
            -o "$archive.part"
        printf '%s  %s\n' "$digest" "$archive.part" | shasum -a 256 -c -
        mv "$archive.part" "$archive"
    fi
done < SHA256SUMS
shasum -a 256 -c SHA256SUMS
