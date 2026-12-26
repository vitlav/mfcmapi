import os, re, sys, shlex
from pathlib import Path
from xml.etree import ElementTree

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=False)
openmfc = Path(sys.argv[3]).resolve()
if not (openmfc / "winegcc/window.cpp").is_file():
    sys.exit("OpenMFC winegcc backend not found")
os.chdir(out)
sdk = Path(os.environ.get("LLVM_MINGW", "/opt/llvm-mingw-msvcrt-x86_64")).resolve()
inc = sdk / "include"
target = "x86_64-w64-mingw32"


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
    for d in ("UI", "fuzz", "core", "mapistub")
    for p in (src / d).rglob("*")
    if p.suffix.lower() in (".h", ".cpp", ".rc", ".rc2")
]
files.append(src / "StdAfx.h")
# Embed the same application manifest as the Visual Studio build (RT_MANIFEST, ID 1).
Path("application.manifest").symlink_to(src / "mfcmapi.exe.manifest")
save("manifest.rc", 'LANGUAGE 0, 0\n1 24 "application.manifest"\n')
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
if not re.search(r"__CRT_UUID_DECL\s*\(\s*ITextDocument\s*,", (inc / "tom.h").read_text()):
    (aliases / "tom.h").symlink_to(openmfc / "winegcc/compat/tom.h")
if not (aliases / "Res").is_symlink():
    (aliases / "Res").symlink_to(root / "core/res")
for asset in (src / "core/res").iterdir():
    if asset.suffix.lower() in (".bmp", ".cur", ".ico"):
        (root / "core/res" / asset.name).symlink_to(asset)
(root / "core/res/MFCMAPI64x64_Logo.bmp").symlink_to("MFCMAPI64x64_logo.bmp")
# Use the release numbers from the tag for the numeric and string versions.
version = root / "core/res/bldver.rc"
text = version.read_text()
for key, value in {
    "rmj": "26",
    "rup": "26337",
    "rmn": "01",
}.items():
    text = re.sub(
        r"^#define " + key + r" +.*", "#define " + key + " " + value, text, flags=re.M
    )
save(version, text)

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
    "-fno-delete-null-pointer-checks",
    "-Wno-ignored-attributes",
    "-Wno-invalid-offsetof",
    "-Wno-undefined-inline",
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
    "  command = wrc -m64 -D_WIN64 -DUNICODE -DVER_LEGALCOPYRIGHT_YEAR=2026 -Isource -Ialiases -I/usr/include/wine/windows -I"
    + shlex.quote(str(inc))
    + " -o $out $in",
    "build manifest.res: res manifest.rc | application.manifest",
    "build gui.res: res source/core/res/MFCMapi.rc | source/core/res/MFCMapi.rc2 source/core/res/bldver.rc source/core/res/Resource.h",
]
objs = []
gui_flags = shlex.join(
    [
        "-D_WINDOWS",
        "-I" + str(openmfc / "include/openmfc"),
        "-I" + str(openmfc / "include"),
        "-DOPENMFC_LEGACY_HANDLERS",
    ]
)


def compile_unit(path, extra=""):
    obj = str(path).replace("/", "_") + ".o"
    objs.append(obj)
    lines.append(f"build {obj}: cpp source/{path}")
    if extra:
        lines.append("  extra = " + extra)


for pr in ("mapistub/mapistub.vcxproj", "core/core.vcxproj", "MFCMapi.vcxproj"):
    for path in project(pr):
        compile_unit(path, gui_flags if pr == "MFCMapi.vcxproj" else "")
for unit in sorted((openmfc / "winegcc").glob("*.cpp")):
    path = Path("openmfc") / unit.name
    save(root / path, unit.read_text())
    compile_unit(path, gui_flags)
lines += [
    "rule link",
    "  description = LINK $out",
    "  command = bash "
    + shlex.quote(str(here / "link.sh"))
    + " $out $in > $out.log 2>&1 || (head -60 $out.log; exit 1)",
    "build MFCMAPI.exe: link " + " ".join(objs) + " gui.res manifest.res",
    "default MFCMAPI.exe",
]
save(root / "check-themes.cpp", (here / "check-themes.cpp").read_text())
lines += [
    "build check-themes.o: cpp source/check-themes.cpp",
    "  extra = " + gui_flags,
    "build check-themes.exe: link check-themes.o " + " ".join(objs) + " gui.res",
]
save("build.ninja", "\n".join(lines) + "\n")
