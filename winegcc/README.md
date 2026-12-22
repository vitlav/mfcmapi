# Build MrMAPI on Linux

This build uses wineg++ for all 118 C++ source files and wrc for console
resources. The default is x64. Export ARCH=i686 for 32-bit Outlook. The GUI still uses MFC.

Tested on ALT Linux with WINE@Etersoft development tools 11.22.1, Clang and
LLD 21.1.8, and the LLVM-MinGW 20230614 MSVCRT distribution. The latter
supplies headers, target startup objects, import libraries, libc++ and unwind
support. Only the files under include, the target sysroot and lib/clang are
used from that distribution. The build also needs Python 3, Bash, Ninja
and file. Set LLVM_MINGW to the absolute path of the SDK root.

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

Run from the root of a checkout with the mapistub submodule initialized.

```sh
export LLVM_MINGW=/opt/llvm-mingw-msvcrt-x86_64
work=$(mktemp -d "${TMPDIR:-/tmp}/mrmapi.XXXXXXXX") || exit 1
winegcc/build.sh "$work/build"
xvfb-run -a winegcc/check.sh "$work/build"
```

The build directory must be new. It holds a normalized source copy,
case-sensitive include aliases, Ninja files, per-object logs, MrMAPI.exe and
check-rules.exe. Set JOBS to change the default of six parallel compilations.
Run build.sh again with a fresh directory after editing the checkout.

The local tests use a fresh temporary prefix, without a mail profile. They
check help, a property tag, an error code and the JSON rules formatter.
The default loader and server are in /usr/lib/wine-etersoft.
The JSON test covers partial results, embedded control characters, UTF-16
surrogate pairs and rejection of malformed input. No Outlook data is needed.

For environments where the initial wineboot cannot finish, pass an idle
clean template prefix as the second argument to check.sh. The tests use
a disposable copy. The build supplies CRT/SAL names and unqualified
min/max overloads through winegcc/compat.h for the shared MAPI sources.

Clang's MS compatibility mode supports the original L#arg wide strings.
The MS compatibility version enables char16_t and char32_t, and the GNU
version flag keeps MinGW's GNU declarations available to libc++.
