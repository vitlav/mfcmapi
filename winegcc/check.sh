#!/bin/bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" -eq 2 ]; then template=$(realpath "$2"); fi
cd "$1"
WINEPREFIX=$(mktemp -d "${TMPDIR:-/tmp}/mrmapi-wine.XXXXXXXX")
export WINEPREFIX
if [ "$#" -eq 2 ]; then
    test -f "$template/system.reg"
    cp -a --reflink=auto "$template/." "$WINEPREFIX/"
fi
export WINESERVER=${WINESERVER:-/usr/lib/wine-etersoft/wineserver} WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml,winedbg.exe='
wine=${WINE64:-/usr/lib/wine-etersoft/wine64}
echo "Prefix $WINEPREFIX"
run_test() {
    local log=$1
    shift
    local status=0
    timeout 90 "$wine" "$@" > "$log.out" 2> "$log.err" || status=$?
    echo "$log exit $status"
    if [ "$status" != 0 ]; then head -20 "$log.err"; fi
    return "$status"
}
run_test help MrMAPI.exe '-?'
run_test tag MrMAPI.exe -NoAddins 0x0037001F
run_test error MrMAPI.exe -NoAddins -Error 0x8004010F
run_test rules check-rules.exe
python3 "$here/check-rules.py"
python3 - <<'PY'
from pathlib import Path
for name, expected in [('help', 'MrMAPI -Error'), ('tag', 'PR_SUBJECT_W,PT_UNICODE'), ('error', 'MAPI_E_NOT_FOUND')]:
    text = Path(name+'.out').read_bytes().decode('utf-16le').replace('\r\n', '\n')
    Path(name+'.txt').write_text(text)
    if expected not in text:
        raise SystemExit(f'{name}: missing {expected}')
    print(f'{name}: {expected} OK')
PY
