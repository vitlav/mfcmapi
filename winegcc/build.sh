#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" != 1 ]; then echo "Usage: $0 NEW_BUILD_DIRECTORY" >&2; exit 2; fi
if [ ! -f "$here/../mapistub/mapistub.vcxproj" ]; then
    echo "Initialize the mapistub submodule first." >&2
    exit 1
fi
python3 "$here/prepare.py" "$here/.." "$1"
ninja -C "$1" -j "${JOBS:-6}" MrMAPI.exe check-rules.exe
file "$1/MrMAPI.exe"
