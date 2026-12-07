"""Caption safe zone: move any caption line that would sit on the speaker's face to just under the chin.
Usage: facesafe.py <work>      (reads cut.mov, words_cut.json, chunks.json; writes "ys" into chunks.json)

For each caption line it reads its start, middle and end frame (half size, all in one ffmpeg pass), finds the face (macOS: Vision via
faces.swift; Windows: OpenCV YuNet via faces_cv.py in the cvenv), and if the caption band at the default y crosses the face, sets that line's centre to just below
the lowest chin seen. A chin too low for that (caption would pass y 1560, where TikTok's own text starts) puts the
line above the head instead. Lines with no face (back turned, close-ups of things) keep the default y.
"""
import json, os, shutil, subprocess, sys, tempfile
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plat

work = sys.argv[1]
FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
HERE = os.path.dirname(os.path.abspath(__file__))
words = json.load(open(os.path.join(work, "words_cut.json"), encoding="utf-8"))
cfg = json.load(open(os.path.join(work, "chunks.json"), encoding="utf-8"))
CY = cfg.get("y", 1300 if cfg.get("style") == "karaoke" else 1200)
BAND, LOW, MARGIN = 46, 1560, 64  # half caption height, lowest allowed centre, chin -> caption centre

FP = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"
src = os.path.join(work, "cut.mov")
n_, d_ = (subprocess.run([FP, "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", src],
                         capture_output=True, text=True).stdout.strip().split("/") + ["1"])[:2]
fps = float(n_) / float(d_)
SCALE = 2  # frames are read at half size (540x960): one decode pass instead of a seek per frame, Vision finds faces fine
want = {}
for k, ids in enumerate(cfg["chunks"]):
    a, b = words[ids[0]][0], words[ids[-1]][1]
    for t in (a + 0.05, (a + b) / 2, max(a + 0.05, b - 0.05)):
        want.setdefault(int(round(t * fps)), set()).add(k)
frames = sorted(want)
tmp = tempfile.mkdtemp(dir=work)
# one decode of the whole clip at half size, keeping only the frames we need (a select() listing hundreds of frame
# numbers is too long for ffmpeg's expression parser)
dec = subprocess.Popen([FF, "-v", "error", "-i", src, "-vf", "scale=540:960", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
need, n, size = set(frames), 0, 540 * 960 * 3
while need:
    buf = dec.stdout.read(size)
    if len(buf) < size: break
    if n in need:
        Image.frombytes("RGB", (540, 960), buf).save(os.path.join(tmp, f"{n:05d}.png")); need.discard(n)
    n += 1
dec.stdout.close(); dec.kill(); dec.wait()
shots = [(k, os.path.join(tmp, f"{f:05d}.png")) for f in frames for k in want[f]]
if plat.MAC:
    BIN = os.path.join(plat.CACHE, "faces")  # compiled once: interpreting the script per run is slow
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(os.path.join(HERE, "faces.swift")):
        os.makedirs(os.path.dirname(BIN), exist_ok=True)
        subprocess.run(["swiftc", "-O", os.path.join(HERE, "faces.swift"), "-o", BIN], check=True)
    cmd, JAW = [BIN], 0.3  # Vision's box stops around the lower lip; the jaw is ~30% of its height lower
else:
    if not os.path.exists(plat.CV_PY):
        sys.exit(f"facesafe: no OpenCV venv at {plat.CV_VENV} (see INSTALL.md, Windows step)")
    cmd, JAW = [plat.CV_PY, "-I", os.path.join(HERE, "faces_cv.py")], 0.0  # YuNet's box already reaches the chin
out = subprocess.run(cmd + [p for _, p in shots], capture_output=True, text=True, check=True).stdout
face = {}
for line in out.splitlines():
    f = line.split("\t")
    if len(f) == 5: face[f[0]] = (float(f[1]) * SCALE, float(f[2]) * SCALE)
ys, moved = {}, []
for k in range(len(cfg["chunks"])):
    boxes = [face[p] for kk, p in shots if kk == k and p in face]
    if not boxes: continue
    top, chin = min(b[0] for b in boxes), max(b[1] for b in boxes)
    chin += JAW * (chin - top)
    if CY + BAND < top - 10 or CY - BAND > chin: continue  # caption clear of the face already
    y = int(chin + MARGIN)
    if y > LOW: y = int(max(300, top - MARGIN))  # face too low: put it above the head
    ys[str(k)] = y; moved.append(k)
cfg["ys"] = ys
json.dump(cfg, open(os.path.join(work, "chunks.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
shutil.rmtree(tmp)
print(f"{len(moved)} of {len(cfg['chunks'])} lines moved off the face: " + ", ".join(f"{k}->{ys[str(k)]}" for k in moved))
