"""Setup check for khai-editor on macOS or Windows. Standard library only, so it runs before any venv exists.

Usage: python3 doctor.py          (Windows: py doctor.py)
Prints one line per requirement, "OK" or "MISSING" with what to do (see INSTALL.md), and exits 1 if anything
needed is missing. "WARN" lines are optional extras.
"""
import glob, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plat

HOME = plat.HOME
SK = os.path.join(HOME, ".claude", "skills", "claude-shorts")
PY = plat.venv_python(os.path.join(HOME, ".cache", "claude-shorts", "venv"))
EXE = ".exe" if plat.WIN else ""
rows, bad = [], 0


def row(ok, name, detail, fix="", need=True):
    global bad
    tag = "OK" if ok else ("MISSING" if need else "WARN")
    if not ok and need: bad += 1
    rows.append(f"{tag:8} {name:22} {detail if ok else fix}")


def runs(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).returncode == 0
    except Exception:
        return False


def tool(name):
    return shutil.which(name) or next((p for p in (os.path.join(HOME, ".cache", "claude-shorts", "bin", name + EXE),
                                                   f"/opt/homebrew/bin/{name}") if os.path.exists(p)), None)


osname = {"Darwin": "macOS", "Windows": "Windows"}.get(plat.SYS, plat.SYS)
row(plat.MAC or plat.WIN, "system", osname, f"{osname}: only macOS and Windows are supported")
row(sys.version_info >= (3, 10), "python", sys.version.split()[0], "Python 3.10 or newer")
row(bool(shutil.which("git")), "git", "found", "install Git" + (" for Windows (winget install Git.Git)" if plat.WIN else
                                                               " (xcode-select --install)"))
for t in ("ffmpeg", "ffprobe"):
    p = tool(t)
    row(bool(p), t, p or "", "brew install ffmpeg" if plat.MAC else "winget install Gyan.FFmpeg, then reopen the terminal")
if plat.MAC:
    row(bool(shutil.which("swiftc")), "swiftc (face check)", "found", "xcode-select --install")

row(os.path.isdir(SK), "claude-shorts skill", SK, f"git clone it into {SK} (INSTALL.md step 3)")
row(os.path.exists(PY) and runs([PY, "-c", "import PIL"]), "claude-shorts venv", PY, "run claude-shorts' setup (INSTALL.md step 3)")
row(bool(tool("whisper-cli")), "whisper-cli", tool("whisper-cli") or "", "claude-shorts' setup installs it (INSTALL.md step 3)")
tr = os.path.join(SK, "scripts", "transcribe.py")
patched = os.path.exists(tr) and "--lang" in open(tr, encoding="utf-8", errors="ignore").read()
row(patched, "claude-shorts patch", "applied", "git apply patches/claude-shorts.patch (INSTALL.md step 4)")
row(os.path.exists(os.path.join(SK, "assets", "fonts", "Inter.ttf")), "Inter font", "found", "comes with claude-shorts")

row(bool(plat.emoji_font()), "emoji font", plat.emoji_font() or "", "no colour emoji font found")
sub = plat.subtitle_faces()
row(bool(sub), "subtitle font", sub and sub[(0, 0)][0] or "", "Avenir Next / Segoe UI not found: captions fall back to Inter",
    need=False)
cv_ok = os.path.exists(plat.CV_PY) and runs([plat.CV_PY, "-c", "import cv2, numpy"])
row(cv_ok, "OpenCV venv", plat.CV_PY, "INSTALL.md step 5" + ("" if plat.WIN else " (only for removing burned-in captions)"),
    need=plat.WIN)  # on Windows it also finds faces for the caption safe zone

P = plat.project()
for sub_ in ("raw", "reference", "exports"):
    d = os.path.join(P, sub_)
    row(os.path.isdir(d), f"folder {sub_}/", d, f"create {d} (INSTALL.md step 6)")

print("\n".join(rows))
print(f"\n{'All set.' if not bad else f'{bad} thing(s) missing.'} ({osname})")
sys.exit(1 if bad else 0)
