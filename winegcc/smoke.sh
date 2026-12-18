#!/bin/bash
# Keep all input events on a private X display, never use the caller's prefix.
set -euo pipefail
exe=$(realpath "${1:?Usage: smoke.sh MFCMAPI.exe CLEAN_WIN64_TEMPLATE}")
template=$(realpath "${2:?Provide an initialized, idle win64 test prefix}")
grep -q '^#arch=win64' "$template/system.reg"
here=$(cd "$(dirname "$0")" && pwd)
WINEPREFIX=$(mktemp -d "${TMPDIR:-/tmp}/mfcmapi-test.XXXXXXXX")
export WINEPREFIX
export WINESERVER=${WINESERVER:-/usr/lib/wine-etersoft/wineserver}
export WINE64=${WINE64:-/usr/lib/wine-etersoft/wine64}
export WINEDLLOVERRIDES='mscoree,mshtml,winedbg.exe='
export WINEDEBUG=-all
echo "Test prefix $WINEPREFIX"
cp -a --reflink=auto "$template/." "$WINEPREFIX/"
cd "$WINEPREFIX"
xvfb-run -a -s '-screen 0 1280x900x24' python3 "$here/smoke.py" "$exe"
