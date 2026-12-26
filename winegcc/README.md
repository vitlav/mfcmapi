# MFCMAPI x64 on Wine

This branch builds the graphical application from tag 26.0.26337.01.
The console port lives on the separate codex/mrmapi-winegcc branch.
Initialize the mapistub submodule at the commit recorded in this checkout.
Use the [OpenMFC winegcc backend](https://github.com/vitlav/openmfc/tree/9d76b42cadd6d09d6d08a73688d7f68774f054e1/winegcc)
from branch codex/winegcc-x64. Its sources link directly into the EXE.

The GUI build embeds the upstream mfcmapi.exe.manifest as RT_MANIFEST
resource 1. This selects Common Controls 6 on Windows. Deploy MFCMAPI.exe
without a separate manifest.

Use wrc from [Wine !492](https://gitlab.eterfund.ru/wine/wine-rebased/-/merge_requests/492)
or a build containing those fixes. Put that wrc first on PATH before
running the build. For an uninstalled build, a wrapper can select its NLS
data as well.

    #!/bin/sh
    exec /path/to/build/tools/wrc/wrc --nls-dir=/path/to/wine/nls "$@"

The original MFCMapi.rc2 contains a multiline string that older wrc rejects.

For AppxPackaging.h the build prefers the target SDK. With LLVM-MinGW
20230614 use appxpackaging.h from [Wine !503](https://gitlab.eterfund.ru/wine/wine-rebased/-/merge_requests/503).
The default directory is /usr/include/wine/windows. To use a checkout or
a different install prefix, set the directory before running build.sh.

    export WINE_INCLUDE=/path/to/wine/include

## C++/WinRT

Use the original Microsoft JSON implementation in the application. Generate
the projection once with curl, unzip, sha256sum, Xvfb and Wine. The script
checks the pinned NuGet packages and works in a copy of the clean prefix.

    ./winegcc/cppwinrt.sh "${TMPDIR:-/tmp}/mapi-sdk" /path/to/clean-win64-prefix
    export CPPWINRT_INCLUDE="${TMPDIR:-/tmp}/mapi-sdk/sdk"

Alternatively set CPPWINRT_INCLUDE to a directory containing winrt/Windows.Data.Json.h
and winrt/Windows.Foundation.Collections.h. At runtime, JSON support requires
the Wine fix for [#21240](https://bugs.etersoft.ru/show_bug.cgi?id=21240).
Set WINE64 and WINESERVER to the matching loader and server for the tests.
The stock 11.22.1-eter1 runtime lacks the required interfaces.

## Build

Tested on ALT Linux with WINE@Etersoft 11.22.1-eter1 development tools,
Clang and LLD 21.1.8, LLVM-MinGW 20230614 MSVCRT,
Bash, Python 3, Ninja and file. Run from the repository root.

    export LLVM_MINGW=/opt/llvm-mingw-msvcrt-x86_64
    JOBS=6 ./winegcc/build.sh /path/to/openmfc "${TMPDIR:-/tmp}/mfcmapi-build"

Choose a new build directory. The script stages source files,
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

To exercise the original theme parser with the examples from the checkout,
build the console test and pass an absolute Windows directory containing
the JSON files. Use a disposable prefix and the patched Wine runtime.

    ninja -C "${TMPDIR:-/tmp}/mfcmapi-build" check-themes.exe
    xvfb-run -a "$WINE64" "${TMPDIR:-/tmp}/mfcmapi-build/check-themes.exe" 'C:\themes'

## Limits

This is a startup port. The OpenMFC backend implements a subset of MFC.
The test does not log on to MAPI or validate live stores, add-ins, external
themes or all editor dialogs. A 64-bit MAPI provider is needed for mail
testing.

Clang's MS compatibility mode supports the original L#arg wide strings.
The MS compatibility version enables char16_t and char32_t, and the GNU
version flag keeps MinGW's GNU declarations available to libc++.
