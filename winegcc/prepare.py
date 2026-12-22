import os, re, sys, shlex
from pathlib import Path
from xml.etree import ElementTree

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=False)
os.chdir(out)
sdk = Path(os.environ.get("LLVM_MINGW", "/opt/llvm-mingw-msvcrt-x86_64")).resolve()
inc = sdk / "include"
arch = os.environ.get("ARCH", "x86_64")
if arch not in ("x86_64", "i686"):
    raise SystemExit("ARCH must be x86_64 or i686")
target = arch + "-w64-mingw32"


def save(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def project(name):
    p = src / name
    return [
        p.parent.relative_to(src) / item.attrib["Include"].replace("\\", "/")
        for item in ElementTree.parse(p).iterfind(".//{*}ClCompile[@Include]")
    ]


files = [
    p
    for d in ("MrMapi", "core", "mapistub")
    for p in (src / d).rglob("*")
    if p.suffix.lower() in (".h", ".cpp", ".rc", ".rc2")
]
files.append(src / "StdAfx.h")
root = out / "source"
for p in files:
    save(
        root / p.relative_to(src), p.read_text(encoding="utf-8-sig").rstrip("\n") + "\n"
    )
names = {str(p.relative_to(src)).lower(): p.relative_to(src) for p in files}
headers = {
    p.name.lower(): p
    for d in (inc, root / "mapistub/include")
    for p in d.iterdir()
    if p.is_file()
}
# Prefer the target SDK, then the Wine development headers.
if "appxpackaging.h" not in headers:
    wine_inc = Path(os.environ.get("WINE_INCLUDE", "/usr/include/wine/windows")).resolve()
    appx = wine_inc / "appxpackaging.h"
    if not appx.is_file():
        raise SystemExit("Set WINE_INCLUDE to the Wine include directory containing appxpackaging.h")
    headers["appxpackaging.h"] = appx
aliases = out / "aliases"
aliases.mkdir(exist_ok=True)


def alias(name):
    if name.lower() in names:
        real = root / names[name.lower()]
    elif name.lower() in headers:
        real = headers[name.lower()]
        if real.parent == inc and name == real.name:
            return
    else:
        return
    dest = aliases / name
    if not dest.is_symlink():
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to(real)


for p in files:
    rel = p.relative_to(src)
    text = (root / rel).read_text()
    for h in re.findall(r'^\s*#\s*include\s*[<"]([^>"]+)', text, re.M):
        alias(h)
alias("ShlObj.h")
if not (aliases / "Res").is_symlink():
    (aliases / "Res").symlink_to(root / "core/res")
save(
    "console.rc",
    "#include <windows.h>\n#include <core/res/Resource.h>\n#include <core/res/MFCMapi.rc2>\n",
)
cppwinrt = Path(os.environ["CPPWINRT_INCLUDE"]).resolve()
if not (cppwinrt / "winrt/Windows.Data.Json.h").is_file():
    raise SystemExit("Generate C++/WinRT headers first, see winegcc/README.md")
flags = [
    "wineg++",
    "-b",
    target,
    "-std=c++23",
    "-I" + str(cppwinrt),
    *(["-mcx16"] if target.startswith("x86_64") else []),
    "-DUNICODE",
    # MinGW omits its single-evaluation HRESULT_FROM_WIN32 inline at -O0.
    "-O1",
    "-DINLINE_HRESULT_FROM_WIN32",
    "-D_UNICODE",
    "-DNDEBUG",
    "-fms-extensions",
    # MSVC wide stringification (L#arg), with C++ character types and MinGW's GNU CRT declarations.
    "-fms-compatibility",
    "-fms-compatibility-version=19.38",
    "-fgnuc-version=4.2.1",
    "-include",
    str(here / "compat.h"),
    f"-ffile-prefix-map={out}=.",
    "-ffunction-sections",
    "-fdata-sections",
    "-Wno-pragma-pack",
    "-Wno-nonportable-include-path",
    "-Wno-macro-redefined",
    "-Wno-unused-value",
    "-Wno-null-conversion",
    "-ferror-limit=8",
    *[
        "-I" + str(d)
        for d in (inc / "c++/v1", aliases, root / "mapistub/include", root, inc)
    ],
]
lines = [
    "rule cpp",
    "  command = "
    + shlex.join(flags)
    + " $extra -MD -MF $out.d -c $in -o $out > $out.log 2>&1 || (grep -m8 'error:' $out.log; exit 1)",
    "  depfile = $out.d",
    "  deps = gcc",
    "  description = CXX $in",
    "rule res",
    "  command = wrc " + ("-m64 -D_WIN64" if arch == "x86_64" else "-m32") + " -DIDC_STATIC=-1 -DMRMAPI -DUNICODE -DVER_LEGALCOPYRIGHT_YEAR=2026 -Isource -Ialiases -I/usr/include/wine/windows -o $out console.rc",
    "build console.res: res console.rc source/core/res/MFCMapi.rc2 source/core/res/Resource.h source/core/res/bldver.rc",
]
objs = []
for pr in ("MrMapi/MrMAPI.vcxproj", "mapistub/mapistub.vcxproj", "core/core.vcxproj"):
    for path in project(pr):
        obj = str(path).replace("/", "_") + ".o"
        objs.append(obj)
        lines.append(f"build {obj}: cpp source/{path}")
        if pr.startswith("MrMapi"):
            lines.append("  extra = -DMRMAPI -D_CONSOLE")
lines += [
    "rule link",
    "  description = LINK $out",
    f"  command = ARCH={arch} bash "
    + shlex.quote(str(here / "link.sh"))
    + " $out $in > $out.log 2>&1 || (head -60 $out.log; exit 1)",
    "build MrMAPI.exe: link " + " ".join(objs) + " console.res",
    "default MrMAPI.exe",
]
save(root / "check-rules.cpp", (here / "check-rules.cpp").read_text())
lines += [
    "build check-rules.o: cpp source/check-rules.cpp",
    "  extra = -DMRMAPI -D_CONSOLE",
    "build test-main.o: cpp source/MrMapi/MrMAPI.cpp",
    "  extra = -DMRMAPI -D_CONSOLE -Dwmain=MrMapiMain",
    "build check-rules.exe: link check-rules.o test-main.o "
    + " ".join(o for o in objs if o != "MrMapi_MrMAPI.cpp.o")
    + " console.res",
]
save("build.ninja", "\n".join(lines) + "\n")
