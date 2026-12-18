# MFCMAPI x64 on Wine

This branch builds the graphical application from tag 26.0.26337.01.
The console port lives on the separate codex/mrmapi-winegcc branch.
Initialize the mapistub submodule at the commit recorded in this checkout.
Use the [OpenMFC winegcc backend](https://github.com/vitlav/openmfc/tree/5ca414cf4d2e7d32680a8e483f08427c51fc78ae/winegcc)
from branch codex/winegcc-x64. Its sources link directly into the EXE.

## Build

Tested on ALT Linux with WINE@Etersoft 11.22.1-eter1 development tools,
Clang and LLD 21.1.8, LLVM-MinGW 20230614 MSVCRT, nlohmann/json headers,
Bash, Python 3, Ninja and file. Run from the repository root.

    export LLVM_MINGW=/opt/llvm-mingw-msvcrt-x86_64
    JOBS=6 ./winegcc/build.sh /path/to/openmfc "${TMPDIR:-/tmp}/mfcmapi-build"

Choose a new build directory. Set JSON_INCLUDE to the parent of nlohmann
if the headers are outside /usr/include. The script stages source files,
resolves include case differences and prepares version resources for wrc.
UI sources are compiled without textual substitutions. OpenMFC accepts
bare handler names with OPENMFC_LEGACY_HANDLERS. The forced compat.h
header supplies CRT/SAL names and macro-free min/max overloads.
It builds the project C++ sources with wineg++ targeting x86_64-w64-mingw32.
The output is MFCMAPI.exe, a PE32+ Windows GUI executable. Build logs
and per-object compiler diagnostics remain in the output directory.

## Smoke test

Use an idle, disposable 64-bit Wine prefix with default settings, no
mail account, and the startup About dialog enabled. The script makes
a private copy and uses a separate Xvfb display. It requires xvfb-run,
xdotool and ImageMagick import. WINE64 and WINESERVER can override
the Etersoft loader paths.

    ./winegcc/smoke.sh "${TMPDIR:-/tmp}/mfcmapi-build/MFCMAPI.exe" /path/to/clean-win64-prefix

The test starts the executable twice, checks the main and About window
titles, dismisses About, clicks Session and closes with Alt+F4. Check
menu.png in the printed test directory to verify the menu visually.
The second launch also exercises the existing registry key.

## Limits

This is a startup port. The OpenMFC backend implements a subset of MFC.
The test does not log on to MAPI or validate live stores, add-ins, external
themes or all editor dialogs. A 64-bit MAPI provider is needed for mail
testing. No changes to Wine are required by the build.
