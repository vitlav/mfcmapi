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
# Keep case-sensitive aliases and Clang-specific syntax local to the build.
(aliases / "nlohmann").symlink_to(
    Path(os.environ.get("JSON_INCLUDE", "/usr/include")) / "nlohmann"
)
for asset in (src / "core/res").iterdir():
    if asset.suffix.lower() in (".bmp", ".cur", ".ico"):
        (root / "core/res" / asset.name).symlink_to(asset)
(root / "core/res/MFCMAPI64x64_Logo.bmp").symlink_to("MFCMAPI64x64_logo.bmp")
# wrc does not expand MSVC's nested stringification in the version resource.
version = root / "core/res/bldver.rc"
text = version.read_text()
for key, value in {
    "rmj": "26",
    "rup": "26337",
    "rmn": "1",
    "INET_VERSION": '"26.0.26337.01"',
    "VER_LEGALCOPYRIGHT_YEARS": '"1999-2026"',
}.items():
    text = re.sub(
        r"^#define " + key + r" +.*", "#define " + key + " " + value, text, flags=re.M
    )
save(version, text)

for p in (root / "UI").rglob("*"):
    if p.suffix not in (".h", ".cpp"):
        continue
    s = p.read_text()
    s = re.sub(r"(\bON_[A-Z_]+\([^()\n]*,\s*)([a-zA-Z_]\w*)\)", r"\1&ThisClass::\2)", s)
    s = s.replace("L#", 'L"" #')
    s = re.sub(r"(?<![:\w.>])(min|max)\((?!\))", r"std::\1(", s)
    s = re.sub(
        r"\bsizeof (WCHAR|CHAR|DWORD|ULONG|BYTE|WORD|GUID|LARGE_INTEGER|SCROLLBARINFO|MONITORINFO)\b",
        r"sizeof(\1)",
        s,
    )
    if p.suffix == ".cpp":
        s = s.replace("std::min(", "GuiMin(").replace("std::max(", "GuiMax(")
    p.write_text(s)

flags = [
    "wineg++",
    "-b",
    target,
    "-std=c++23",
    "-DUNICODE",
    "-D_UNICODE",
    "-DNDEBUG",
    "-fms-extensions",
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
    "build gui.res: res source/core/res/MFCMapi.rc",
]
objs = []
gui_flags = shlex.join(
    [
        "-D_WINDOWS",
        "-I" + str(openmfc / "include/openmfc"),
        "-I" + str(openmfc / "include"),
        "-include",
        str(here / "compat.h"),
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
    "build MFCMAPI.exe: link " + " ".join(objs) + " gui.res",
    "default MFCMAPI.exe",
]
save("build.ninja", "\n".join(lines) + "\n")
