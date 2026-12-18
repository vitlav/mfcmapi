#!/bin/bash
set -eu
d=${LLVM_MINGW:-/opt/llvm-mingw-msvcrt-x86_64}
case "${ARCH:-x86_64}" in
    x86_64) emu=i386pep; builtins=x86_64 ;;
    i686) emu=i386pe; builtins=i386 ;;
    *) exit 2 ;;
esac
l=$d/${ARCH:-x86_64}-w64-mingw32/lib
ld.lld -m "$emu" --no-insert-timestamp --error-limit=0 --subsystem console --gc-sections --enable-auto-import -o "$1" -L"$l" "$l/crt2u.o" "$l/crtbegin.o" "${@:2}" -Bstatic -lc++ -lc++abi -lunwind -lmingw32 -lmingwex -lmoldname -lmsvcrt -lwinpthread "$d"/lib/clang/*/lib/windows/libclang_rt.builtins-"$builtins".a -lruntimeobject -lversion -lole32 -loleaut32 -luuid -lshlwapi -lcomctl32 -lcrypt32 -lgdi32 -lcomdlg32 -lmsi -lurlmon -lwininet -lbcrypt -ladvapi32 -lshell32 -luser32 -lkernel32 "$l/crtend.o"
