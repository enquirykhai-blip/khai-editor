"""Caption safe zone: move any caption line that would sit on the speaker's face to just under the chin.
Usage: facesafe.py <work>      (reads cut.mov, words_cut.json, chunks.json; writes "ys" into chunks.json)

For each caption line it grabs frames at its start, middle and end, finds the face with macOS Vision
(faces.swift), and if the caption band at the default y crosses the face, sets that line's centre to just below
the lowest chin seen. A chin too low for that (caption would pass y 1560, where TikTok's own text starts) puts the
line above the head instead. Lines with no face (back turned, close-ups of things) keep the default y.
"""
import json, os, shutil, subprocess, sys, tempfile

work = sys.argv[1]
FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
HERE = os.path.dirname(os.path.abspath(__file__))
words = json.load(open(os.path.join(work, "words_cut.json"), encoding="utf-8"))
cfg = json.load(open(os.path.join(work, "chunks.json"), encoding="utf-8"))
CY = cfg.get("y", 1300 if cfg.get("style") == "karaoke" else 1200)
BAND, LOW, MARGIN = 46, 1560, 64  # half caption height, lowest allowed centre, chin -> caption centre

tmp = tempfile.mkdtemp(dir=work); shots = []
for k, ids in enumerate(cfg["chunks"]):
    a, b = words[ids[0]][0], words[ids[-1]][1]
    for j, t in enumerate((a + 0.05, (a + b) / 2, max(a + 0.05, b - 0.05))):
        p = os.path.join(tmp, f"{k:03d}_{j}.png")
        subprocess.run([FF, "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", os.path.join(work, "cut.mov"), "-frames:v", "1", p], check=True)
        shots.append((k, p))
BIN = os.path.expanduser("~/.cache/khai-editor/faces")  # compiled once: interpreting the script per run is slow
if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(os.path.join(HERE, "faces.swift")):
    os.makedirs(os.path.dirname(BIN), exist_ok=True)
    subprocess.run(["swiftc", "-O", os.path.join(HERE, "faces.swift"), "-o", BIN], check=True)
out = subprocess.run([BIN] + [p for _, p in shots], capture_output=True, text=True, check=True).stdout
face = {}
for line in out.splitlines():
    f = line.split("\t")
    if len(f) == 5: face[f[0]] = (float(f[1]), float(f[2]))
ys, moved = {}, []
for k in range(len(cfg["chunks"])):
    boxes = [face[p] for kk, p in shots if kk == k and p in face]
    if not boxes: continue
    top, chin = min(b[0] for b in boxes), max(b[1] for b in boxes)
    chin += 0.3 * (chin - top)  # Vision's box stops around the lower lip; the jaw is ~30% of its height lower
    if CY + BAND < top - 10 or CY - BAND > chin: continue  # caption clear of the face already
    y = int(chin + MARGIN)
    if y > LOW: y = int(max(300, top - MARGIN))  # face too low: put it above the head
    ys[str(k)] = y; moved.append(k)
cfg["ys"] = ys
json.dump(cfg, open(os.path.join(work, "chunks.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
shutil.rmtree(tmp)
print(f"{len(moved)} of {len(cfg['chunks'])} lines moved off the face: " + ", ".join(f"{k}->{ys[str(k)]}" for k in moved))
