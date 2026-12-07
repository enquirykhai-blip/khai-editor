"""Full-screen b-roll from the project's assets/ folder over the cut, with the speaker's voice running underneath.
Usage: broll.py <work> <fps>     (cut.mov -> cut_broll.mov; reads <work>/broll.json)

broll.json: [{"file": "lobby.mp4", "t0": 4.2, "t1": 6.0, "from": 1.5}, {"file": "kolam.jpg", "t0": 9.0, "t1": 10.4}, ...]
  file  a video or picture in assets/ (or a full path); fills the 1080x1920 frame (scaled and centre-cropped)
  t0,t1 cut-timeline seconds it covers (word starts from words_cut.json, like the cards)
  from  where to start inside a video file (default 0); pictures get a slow 4% push so they don't look frozen
Only the picture changes: the audio stays the cut's own.
"""
import json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plat

work, fps = sys.argv[1], sys.argv[2]
_n, _d = (fps.split("/") + ["1"])[:2]; FPS = float(_n) / float(_d)
FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
ASSETS = os.path.join(plat.project(), "assets")
IMG = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp")
items = json.load(open(os.path.join(work, "broll.json"), encoding="utf-8"))

args, chain, last = [FF, "-v", "error", "-y", "-i", os.path.join(work, "cut.mov")], [], "0:v"
for k, b in enumerate(items, 1):
    f = b["file"] if os.path.isabs(b["file"]) else os.path.join(ASSETS, b["file"])
    if not os.path.exists(f): sys.exit(f"broll: no such file {f}")
    t0, t1 = float(b["t0"]), float(b["t1"]); d = t1 - t0
    fill = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
    if f.lower().endswith(IMG):
        args += ["-loop", "1", "-t", f"{d:.3f}", "-i", f]
        n = max(2, round(d * FPS))
        src = (f"[{k}:v]{fill},fps={fps},scale=2160:3840,"
               f"zoompan=z='1+0.04*on/{n}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps={fps}")
    else:
        args += ["-ss", f"{float(b.get('from', 0)):.3f}", "-t", f"{d:.3f}", "-i", f]
        src = f"[{k}:v]{fill},fps={fps}"
    chain.append(f"{src},format=yuv420p,setpts=PTS-STARTPTS+{t0:.3f}/TB[b{k}]")
    chain.append(f"[{last}][b{k}]overlay=enable='between(t,{t0:.3f},{t1:.3f})':eof_action=pass[v{k}]")
    last = f"v{k}"
args += ["-filter_complex", ";".join(chain), "-map", f"[{last}]", "-map", "0:a?", "-c:a", "copy",
         "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", fps,
         os.path.join(work, "cut_broll.mov")]
subprocess.run(args, check=True)
print(f"{len(items)} b-roll pieces -> cut_broll.mov")
