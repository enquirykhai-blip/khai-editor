"""Split layout (the "split graphic" reference style): a near-black ground with a faint dot grid on top, the speaker
in a rounded panel at the bottom, and full-screen cut-aways to the speaker for chosen lines.
Usage: split.py <work> <fps> [--full "t0-t1,t0-t1"] [--ground graphics.mp4 --light]
       (cut.mov -> cut_split.mov, plus "ys" in chunks.json; --ground replaces the black ground with a rendered
        1080x1920 graphics video, --light makes the captions navy for a white ground)

The panel crop follows the face per cut piece (macOS Vision, faces.swift), putting it ~42% down the panel. Caption lines inside a --full range sit low over the chest (y 1530), every other
line on the seam above the panel (y 1290). Graphics (scenes.json) then go on top as usual with overlay.py.
"""
import json, os, shutil, statistics, subprocess, sys, tempfile
from PIL import Image, ImageDraw

work, fps_s = sys.argv[1], sys.argv[2]
n_, d_ = (fps_s.split("/") + ["1"])[:2]; fps = float(n_) / float(d_)
GROUND = sys.argv[sys.argv.index("--ground") + 1] if "--ground" in sys.argv else None  # a rendered graphics video (e.g. a
# claude-video-studio explainer-diagram piece at 1080x1920) used as the ground instead of the black dot grid
LIGHT = "--light" in sys.argv  # light ground: captions turn navy
full = [tuple(float(x) for x in r.split("-")) for r in (sys.argv[sys.argv.index("--full") + 1].split(",") if "--full" in sys.argv else []) if r]
FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FP = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
PX, PY, PW = 34, 1405, 1012  # speaker panel: 34 px side inset, top edge at y 1405, down to the bottom of the frame
PH = H - PY
src = os.path.join(work, "cut.mov")
dur = float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)

# ground: near black with a faint dot grid
g = Image.new("RGB", (W, H), (2, 0, 2)); d = ImageDraw.Draw(g)
for y in range(18, H, 36):
    for x in range(18, W, 36): d.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=(52, 49, 52))
g.save(os.path.join(work, "split_ground.png"))
m = Image.new("L", (PW, PH + 40), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, PW - 1, PH + 39), 28, fill=255)
m.crop((0, 0, PW, PH)).save(os.path.join(work, "split_mask.png"))  # rounded top corners, square at the frame edge

# face position -> panel crop (a band as wide as the frame with the panel's aspect), one crop per cut piece so a
# walking speaker stays in the panel: the middle frame of each piece (segments.json) is read with macOS Vision
CH = round(W * PH / PW)  # crop height in source pixels
pieces, r = [], 0.0
sp = os.path.join(work, "segments.json")
for seg in (json.load(open(sp)) if os.path.exists(sp) else [{"sf": 0, "ef": round(dur * fps)}]):
    n = (seg["ef"] - seg["sf"]) / fps; pieces.append((r, r + n)); r += n
tmp = tempfile.mkdtemp(dir=work); shots = []
for k, (a, b) in enumerate(pieces):
    p = os.path.join(tmp, f"{k:03d}.png")
    subprocess.run([FF, "-v", "error", "-y", "-ss", f"{(a + b) / 2:.2f}", "-i", src, "-frames:v", "1", "-vf", "scale=540:960", p], check=True)
    shots.append(p)
BIN = os.path.expanduser("~/.cache/khai-editor/faces")
if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(os.path.join(HERE, "faces.swift")):
    os.makedirs(os.path.dirname(BIN), exist_ok=True)
    subprocess.run(["swiftc", "-O", os.path.join(HERE, "faces.swift"), "-o", BIN], check=True)
mid = {}
for line in subprocess.run([BIN] + shots, capture_output=True, text=True).stdout.splitlines():
    f = line.split("\t")
    if len(f) == 5: mid[f[0]] = (float(f[1]) + float(f[2])) / 2 * 2
shutil.rmtree(tmp)
known = [mid[p] for p in shots if p in mid]
face_y = statistics.median(known) if known else H * 0.35
ys_crop, last = [], face_y
for p in shots:
    last = mid.get(p, last)  # no face in this piece (back turned): keep the previous framing
    ys_crop.append(int(min(max(last - 0.42 * CH, 0), H - CH)))
cy_expr = str(ys_crop[-1])
for (a, b), y in reversed(list(zip(pieces, ys_crop))[:-1]):
    cy_expr = f"if(lt(t\\,{b:.3f})\\,{y}\\,{cy_expr})"
cy = cy_expr
en = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in full) or "0"
fc = (f"[0:v]crop={W}:{CH}:0:{cy},scale={PW}:{PH},format=rgba[c];[c][2:v]alphamerge[p];"
      f"[1:v][p]overlay={PX}:{PY}[b];[0:v]format=yuv420p[f];[b][f]overlay=0:0:enable='{en}',format=yuv420p[v]")
ground_in = ["-i", GROUND] if GROUND else ["-loop", "1", "-i", os.path.join(work, "split_ground.png")]
subprocess.run([FF, "-v", "error", "-y", "-i", src, *ground_in,
                "-loop", "1", "-i", os.path.join(work, "split_mask.png"), "-filter_complex", fc, "-map", "[v]", "-map", "0:a",
                "-c:v", "h264_videotoolbox", "-b:v", "40M", "-c:a", "copy", "-r", fps_s, "-shortest",
                os.path.join(work, "cut_split.mov")], check=True)

# captions: seam above the panel, or low over the chest during a full-screen cut-away
cp = os.path.join(work, "chunks.json")
if os.path.exists(cp):
    cfg = json.load(open(cp, encoding="utf-8")); words = json.load(open(os.path.join(work, "words_cut.json"), encoding="utf-8"))
    ys = {}
    for k, ids in enumerate(cfg["chunks"]):
        t = words[ids[0]][0]
        ys[str(k)] = 1530 if any(a <= t < b for a, b in full) else 1290
    cfg["ys"] = ys; cfg["style"] = "split-light" if LIGHT else "split"
    json.dump(cfg, open(cp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(known)} of {len(pieces)} pieces with a face, crop y {min(ys_crop)}..{max(ys_crop)}, {len(full)} full-screen ranges -> cut_split.mov")
