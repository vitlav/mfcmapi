#!/bin/bash
set -euo pipefail
export LLVM_MINGW=$(realpath "${LLVM_MINGW:-/opt/llvm-mingw-msvcrt-x86_64}")
here=$(cd "$(dirname "$0")" && pwd)
if [ "$#" != 2 ]; then echo "Usage: $0 OPENMFC_CHECKOUT NEW_BUILD_DIR" >&2; exit 2; fi
python3 "$here/prepare.py" "$here/.." "$2" "$1"
ninja -C "$2" -j "${JOBS:-6}" 2>&1 | tee "$2/build.log"
file "$2/MFCMAPI.exe"
