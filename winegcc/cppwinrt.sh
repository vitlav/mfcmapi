#!/bin/bash
# Generate a projection using Microsoft.Windows.CppWinRT and the Windows SDK contracts.
set -euo pipefail
out=$(realpath -m "${1:?Usage: cppwinrt.sh NEW_DIRECTORY CLEAN_PREFIX}")
template=$(realpath "${2:?Provide an idle win64 template prefix}")
grep -q '^#arch=win64' "$template/system.reg"
mkdir "$out"
cd "$out"
fetch() {
    local package=$1 version=$2 digest=$3
    curl -fsSL "https://api.nuget.org/v3-flatcontainer/$package/$version/$package.$version.nupkg" -o "$package.zip"
    echo "$digest  $package.zip" | sha256sum -c -
    unzip -q "$package.zip" -d "$package"
}
fetch microsoft.windows.cppwinrt 2.0.240405.15 e889007b5d9235931e7340ddf737d2c346eebdd23c619f1f4f2426a2aae47180
fetch microsoft.windows.sdk.contracts 10.0.22621.2428 dbeba07806dacdb38a8f6e4677e2b06c52d79aeab58e0f5b38191bd41314e416
export WINEPREFIX=$(mktemp -d "${TMPDIR:-/tmp}/cppwinrt.XXXXXXXX")
cp -a --reflink=auto "$template/." "$WINEPREFIX/"
export WINESERVER=${WINESERVER:-/usr/lib/wine-etersoft/wineserver}
export WINEDLLOVERRIDES='mscoree,mshtml,winedbg.exe='
xvfb-run -a "${WINE64:-/usr/lib/wine-etersoft/wine64}" microsoft.windows.cppwinrt/bin/cppwinrt.exe \
    -in microsoft.windows.sdk.contracts/ref/netstandard2.0 -out sdk -include Windows.Data.Json Windows.Foundation
test -s sdk/winrt/Windows.Data.Json.h
printf 'export CPPWINRT_INCLUDE=%q\n' "$out/sdk"
