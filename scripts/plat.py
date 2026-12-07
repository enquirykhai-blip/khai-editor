"""Where things live on macOS and on Windows (Linux only as a fallback for testing).

Imported by the other scripts, so a path that differs per OS is decided here once.
"""
import os, platform

SYS = platform.system()  # "Darwin", "Windows" or "Linux"
MAC, WIN = SYS == "Darwin", SYS == "Windows"
HOME = os.path.expanduser("~")
WINFONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def venv_python(venv):
    """A venv's python: bin/python on macOS/Linux, Scripts\\python.exe on Windows."""
    return os.path.join(venv, "Scripts", "python.exe") if WIN else os.path.join(venv, "bin", "python")


# OpenCV venv: dewm.py (burned-in caption removal) everywhere, face detection on Windows
CV_VENV = os.path.join(HOME, ".cache", "bilik-tour", "cvenv")
CV_PY = venv_python(CV_VENV)
CACHE = os.path.join(HOME, ".cache", "khai-editor")


def _first(paths):
    for p in paths:
        if os.path.exists(p): return p
    return None


def emoji_font():
    """Colour emoji font: Apple Color Emoji (macOS), Segoe UI Emoji (Windows), Noto Color Emoji (Linux)."""
    return _first(["/System/Library/Fonts/Apple Color Emoji.ttc",
                   os.path.join(WINFONTS, "seguiemj.ttf"),
                   "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
                   "/usr/share/fonts/noto/NotoColorEmoji.ttf"])


def subtitle_faces():
    """Subtitle-style caption font, {(bold, italic): (path, index)}, or None (callers then use Inter).

    macOS: Avenir Next (Medium for normal words, Bold for keywords, italic faces for emphasis).
    Windows: Segoe UI, the closest clean humanist sans every Windows has (Regular / Bold / Italic / Bold Italic)."""
    av = "/System/Library/Fonts/Avenir Next.ttc"
    if os.path.exists(av):
        return {(0, 0): (av, 5), (0, 1): (av, 6), (1, 0): (av, 0), (1, 1): (av, 1)}
    seg = {(0, 0): "segoeui.ttf", (0, 1): "segoeuii.ttf", (1, 0): "segoeuib.ttf", (1, 1): "segoeuiz.ttf"}
    seg = {k: os.path.join(WINFONTS, v) for k, v in seg.items()}
    if all(os.path.exists(p) for p in seg.values()):
        return {k: (p, 0) for k, p in seg.items()}
    return None


def desktop():
    """The user's Desktop folder. On Windows it is often moved into OneDrive, so ask the shell where it is."""
    if WIN:
        import subprocess
        try:
            p = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                               capture_output=True, text=True, timeout=20).stdout.strip()
            if p and os.path.isdir(p): return p
        except Exception:
            pass
    return os.path.join(HOME, "Desktop")


def project():
    """$P: the user's project folder with raw/, reference/ and exports/."""
    return os.path.join(desktop(), "AI Video Editor")
