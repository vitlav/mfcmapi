#!/bin/bash
set -eu
d=$LLVM_MINGW
l=$d/x86_64-w64-mingw32/lib
out=$1
shift
subsystem=windows
if [[ $out = check-themes.exe ]]; then subsystem=console; fi
ld.lld -m i386pep --no-insert-timestamp --subsystem "$subsystem" --gc-sections \
    --enable-auto-import -o "$out" -L"$l" "$l/crt2u.o" "$l/crtbegin.o" "$@" \
    -Bstatic -lc++ -lc++abi -lunwind -lmingw32 -lmingwex -lmoldname -lmsvcrt \
    -lwinpthread "$d"/lib/clang/*/lib/windows/libclang_rt.builtins-x86_64.a \
    -lmsimg32 -lruntimeobject -lversion -lole32 -loleaut32 -luuid -lshlwapi -lcomctl32 -lcrypt32 \
    -lgdi32 -lcomdlg32 -lmsi -lurlmon -lwininet -lbcrypt -ladvapi32 -lshell32 \
    -luser32 -lkernel32 "$l/crtend.o"
