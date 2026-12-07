"""Background-noise removal for the speaker's voice (aircond, traffic, fan, crowd, room hum), video stream copied.
Usage: denoise.py <in> <out.mov> [--level auto|light|normal|strong|off]       -> cleaned copy, use it as the clip
       denoise.py <in> --check                                               -> only measure, write nothing

How: an 80 Hz high-pass (rumble, handling), then RNNoise (ffmpeg arnndn, a neural network trained to keep speech
and drop everything else), then for noisy clips a light FFT denoise (afftdn) for the hiss RNNoise leaves.
--level auto (default) picks from the measured signal-to-noise ratio: under 18 dB strong, under 30 dB normal,
else light. Prints the noise floor and the speech level before and after: the floor should drop a lot, the
speech level by no more than ~2 dB (more means the voice itself is being eaten: go one level down).
The RNNoise model (~300 KB, GregorR/rnnoise-models "sh", made for general speech recordings) downloads once to
~/.cache/khai-editor/rnnoise/.
"""
import os, shutil, subprocess, sys, urllib.request
import numpy as np

URL = "https://raw.githubusercontent.com/GregorR/rnnoise-models/master/somnolent-hogwash-2018-09-01/sh.rnnn"
MDIR = os.path.join(os.path.expanduser("~"), ".cache", "khai-editor", "rnnoise")
FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
LEVELS = {"light": (0.7, None), "normal": (0.9, 8), "strong": (1.0, 14)}  # RNNoise mix, afftdn reduction dB


def levels(path):
    """(noise floor dB, speech dB): 10th and 95th percentile of 50 ms RMS over the whole clip."""
    raw = subprocess.run([FF, "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = len(x) // 800
    if n < 10: sys.exit("denoise: no audio or too short")
    db = 20 * np.log10(np.sqrt((x[:n * 800].reshape(n, 800) ** 2).mean(axis=1)) + 1e-7)
    return float(np.percentile(db, 10)), float(np.percentile(db, 95))


args = sys.argv[1:]
src = args[0]
fl, sp = levels(src)
snr = sp - fl
print(f"before: noise floor {fl:.1f} dB, speech {sp:.1f} dB, signal-to-noise {snr:.1f} dB")
if "--check" in args: sys.exit(0)
out = os.path.abspath(args[1])
level = args[args.index("--level") + 1] if "--level" in args else "auto"
if level == "auto": level = "strong" if snr < 18 else "normal" if snr < 30 else "light"
if level == "off":
    shutil.copyfile(src, out); print("level off: copied unchanged"); sys.exit(0)

model = os.path.join(MDIR, "sh.rnnn")
if not os.path.exists(model) or os.path.getsize(model) < 100_000:
    os.makedirs(MDIR, exist_ok=True)
    urllib.request.urlretrieve(URL, model + ".part"); os.replace(model + ".part", model)
mix, nr = LEVELS[level]
# the model is passed by its bare name and ffmpeg runs inside its folder: a Windows path ("C:/...") has a colon,
# which the filter parser would read as an option separator
af = f"highpass=f=80,arnndn=m=sh.rnnn:mix={mix}" + (f",afftdn=nr={nr}:nf=-50:tn=1" if nr else "")
subprocess.run([FF, "-v", "error", "-y", "-i", os.path.abspath(src), "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
                "-af", af, "-c:a", "pcm_s16le", "-ar", "48000", out], cwd=MDIR, check=True)
fl2, sp2 = levels(out)
print(f"after ({level}): noise floor {fl2:.1f} dB ({fl2 - fl:+.1f}), speech {sp2:.1f} dB ({sp2 - sp:+.1f}), "
      f"signal-to-noise {sp2 - fl2:.1f} dB -> {out}")
if sp2 - sp < -2.5 and level != "light":
    print("warning: the speech level dropped more than 2.5 dB; try one level lighter")
