# Build 32-bit MrMAPI on Linux

This build uses wineg++ for all 118 C++ source files and wrc for console
resources. It targets 32-bit Outlook. The GUI still uses MFC.

Tested on ALT Linux with WINE@Etersoft development tools 11.22.1, Clang and
LLD 21.1.8, and the LLVM-MinGW 20230614 MSVCRT distribution. The latter
supplies headers, i686 startup objects, import libraries, libc++ and unwind
support. Only the files under include, i686-w64-mingw32 and lib/clang are
used from that distribution. The build also needs Python 3, Bash, Ninja
and file. Set LLVM_MINGW to the absolute path of the SDK root.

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
check.sh uses the WINE@Etersoft loader and server in /usr/lib/wine-etersoft.
The JSON test covers partial results, embedded control characters, UTF-16
surrogate pairs and rejection of malformed input. No Outlook data is needed.

For environments where the initial wineboot cannot finish, pass an idle
clean template prefix as the second argument to check.sh. The tests use
a disposable copy. The build supplies CRT/SAL names and unqualified
min/max overloads through winegcc/compat.h for the shared MAPI sources.
