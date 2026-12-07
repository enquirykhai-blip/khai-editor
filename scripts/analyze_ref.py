"""Reverse-engineer a reference video: measures what can be measured, and makes the stills Claude reads the rest from.
Usage: <cvenv python> -I analyze_ref.py <video> <out_dir>

Measures (written to <out_dir>/analysis.json, summary printed):
  shots      every cut (ffmpeg scene score), each shot's length, cuts per 10 s, pace over the video
  motion     per shot: zoom in/out and how much, its easing (linear / ease-in / ease-out / ease-in-out), punch-ins
             without a cut (a scale jump of 5%+ in 0.1 s), camera drift
  b-roll     per shot: speaker on camera (face found and big) or b-roll, and where the b-roll sits in the timeline
  audio      loudness (LUFS), onsets (hits, sound effects, beats) per 10 s, steady tempo if any, cuts that land on an
             onset, speech pauses
Makes, for Claude to read typography, hierarchy and caption style by eye:
  shots.jpg      one labelled frame per shot (index, start time, length, A = speaker / B = b-roll)
  hook.jpg       a frame every 0.5 s through the first 6 s (hook text: size, weight, position, how it builds)
  stills/        full-size frames at each shot's middle, to crop text from at 2x
"""
import json, math, os, re, shutil, subprocess, sys
import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import faces_cv

src, out = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(out, "stills"), exist_ok=True)
FF, FP = shutil.which("ffmpeg"), shutil.which("ffprobe")


def probe():
    j = json.loads(subprocess.run([FP, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", src],
                                  capture_output=True, text=True, check=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = (v["r_frame_rate"].split("/") + ["1"])[:2]
    return int(v["width"]), int(v["height"]), float(n) / float(d), float(j["format"]["duration"]), \
        any(s["codec_type"] == "audio" for s in j["streams"])


W0, H0, FPS, DUR, HAS_AUDIO = probe()

# ---------- shots ----------
log = subprocess.run([FF, "-hide_banner", "-i", src, "-an", "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
cuts = []
for t in (float(m) for m in re.findall(r"pts_time:([0-9.]+)", log)):
    if t > 0.15 and (not cuts or t - cuts[-1] > 0.2) and DUR - t > 0.15: cuts.append(round(t, 3))
edges = [0.0] + cuts + [DUR]
shots = [{"i": k, "start": round(a, 2), "end": round(b, 2), "len": round(b - a, 2)} for k, (a, b) in enumerate(zip(edges, edges[1:]))]
lens = np.array([s["len"] for s in shots])

# ---------- motion: zoom and drift between frames 0.1 s apart ----------
SW, SH, STEP = 270, 480, 10
dec = subprocess.Popen([FF, "-v", "error", "-i", src, "-vf", f"fps={STEP},scale={SW}:{SH}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                       stdout=subprocess.PIPE)
orb, bf = cv2.ORB_create(600), cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
steps, prev, k = [], None, 0  # (t, log scale, drift px)
while True:
    buf = dec.stdout.read(SW * SH)
    if len(buf) < SW * SH: break
    img = np.frombuffer(buf, np.uint8).reshape(SH, SW); t = k / STEP; k += 1
    kp, des = orb.detectAndCompute(img, None)
    if prev is not None and des is not None and prev[1] is not None and not any(t - 1 / STEP <= c <= t for c in cuts):
        m = bf.match(prev[1], des)
        if len(m) >= 12:
            a = np.float32([prev[0][x.queryIdx].pt for x in m]); b = np.float32([kp[x.trainIdx].pt for x in m])
            M, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=2.0)
            if M is not None and inl is not None and inl.sum() >= 10:
                s = math.hypot(M[0, 0], M[1, 0])
                if 0.8 < s < 1.25: steps.append((t, math.log(s), math.hypot(M[0, 2], M[1, 2])))
    prev = (kp, des)
dec.wait()


def easing(curve):
    """curve: cumulative zoom from 0 to 1 at equal time steps -> name, from where it is at 25/50/75% of the shot."""
    n = len(curve) - 1
    q = [curve[round(n * f)] for f in (0.25, 0.5, 0.75)]
    if q[0] < 0.15 and q[2] > 0.85: return "ease-in-out"
    if q[1] > 0.62: return "ease-out"
    if q[1] < 0.38: return "ease-in"
    return "linear"


punches = []
for s in shots:
    st = [x for x in steps if s["start"] < x[0] <= s["end"]]
    for t, ls, _ in st:
        if abs(ls) > math.log(1.05): punches.append({"t": round(t, 2), "scale": round(math.exp(ls), 3)})
    smooth = [x for x in st if abs(x[1]) <= math.log(1.05)]
    total = math.exp(sum(x[1] for x in smooth))
    s["zoom"] = round(total, 3)
    s["drift_px_s"] = round(sum(x[2] for x in smooth) / max(1, len(smooth)) * STEP * W0 / SW, 1)
    if abs(total - 1) < 0.02 or len(smooth) < 4:
        s["move"] = "static" if s["drift_px_s"] < 40 else "handheld/pan"
    else:
        c = np.cumsum([x[1] for x in smooth]); c = c / c[-1] if c[-1] else c
        s["move"] = ("zoom in " if total > 1 else "zoom out ") + easing([0.0] + list(np.clip(c, 0, 1)))

# ---------- speaker or b-roll: face in the middle of each shot; full-size stills ----------
for s in shots:
    p = os.path.join(out, "stills", f"shot_{s['i']:02d}.jpg")
    subprocess.run([FF, "-v", "error", "-y", "-ss", f"{(s['start'] + s['end']) / 2:.3f}", "-i", src, "-frames:v", "1", "-q:v", "2", p])
    img = cv2.imread(p)
    f = faces_cv.largest(cv2.resize(img, (540, round(540 * img.shape[0] / img.shape[1])))) if img is not None else None
    s["face_w"] = round(float(f[3] - f[2]) / 540, 3) if f else 0.0
    s["roll"] = "A" if s["face_w"] >= 0.12 else "B"  # A = speaker on camera, B = b-roll / product / room

# ---------- contact sheets ----------
def sheet(paths_labels, cols, tw, name):
    cols = max(1, min(cols, len(paths_labels))); th = round(tw * 16 / 9); rows = math.ceil(len(paths_labels) / cols)
    can = np.full((rows * (th + 26), cols * tw, 3), 255, np.uint8)
    for n, (p, lab) in enumerate(paths_labels):
        im = cv2.imread(p)
        if im is None: continue
        r, c = divmod(n, cols); y, x = r * (th + 26), c * tw
        can[y:y + th, x:x + tw] = cv2.resize(im, (tw, th))
        cv2.putText(can, lab, (x + 4, y + th + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(os.path.join(out, name), can, [cv2.IMWRITE_JPEG_QUALITY, 88])


sheet([(os.path.join(out, "stills", f"shot_{s['i']:02d}.jpg"), f"#{s['i']} {s['start']:.1f}s {s['len']:.1f}s {s['roll']}")
       for s in shots[:60]], 10, 160, "shots.jpg")
hook = []
for n in range(13):
    t = n * 0.5
    if t >= DUR: break
    p = os.path.join(out, "stills", f"hook_{n:02d}.jpg")
    subprocess.run([FF, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-q:v", "2", p]); hook.append((p, f"{t:.1f}s"))
sheet(hook, 7, 240, "hook.jpg")

# ---------- audio rhythm ----------
audio = {}
if HAS_AUDIO:
    SR, HOP, NF = 22050, 256, 1024
    raw = subprocess.run([FF, "-v", "error", "-i", src, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    nfr = max(0, (len(x) - NF) // HOP)
    fr = np.lib.stride_tricks.as_strided(x, (nfr, NF), (x.strides[0] * HOP, x.strides[0])) * np.hanning(NF)
    mag = np.log1p(np.abs(np.fft.rfft(fr, axis=1)) * 10)
    flux = np.r_[0, np.maximum(mag[1:] - mag[:-1], 0).sum(axis=1)]
    rate = SR / HOP; win = int(rate * 0.5)
    med = np.array([np.median(flux[max(0, i - win):i + win]) for i in range(len(flux))])
    gate = 0.3 * (np.percentile(flux, 99) - np.median(flux)) + 1e-9  # a real hit stands well above the local level
    on, last = [], -1
    for i in range(1, len(flux) - 1):
        if flux[i] > med[i] + gate and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1] and i - last > rate * 0.1:
            on.append(round(i / rate, 3)); last = i
    env = flux - flux.mean(); ac = np.correlate(env, env, "full")[len(env) - 1:]
    lo, hi = int(rate * 60 / 180), int(rate * 60 / 60)
    lag = lo + int(np.argmax(ac[lo:hi])); strength = float(ac[lag] / ac[0]) if ac[0] else 0.0
    rms = np.sqrt((fr ** 2).mean(axis=1) + 1e-12); db = 20 * np.log10(rms); quiet = db < db.max() - 35
    pauses, run = [], 0
    for qv in list(quiet) + [False]:
        if qv: run += 1
        else:
            if run / rate >= 0.25: pauses.append(run / rate)
            run = 0
    lufs = re.findall(r"I:\s+(-?[0-9.]+) LUFS", subprocess.run([FF, "-hide_banner", "-i", src, "-af", "ebur128", "-f", "null", "-"],
                                                                capture_output=True, text=True).stderr)
    on_beat = sum(any(abs(c - o) <= 0.08 for o in on) for c in cuts)
    audio = {"lufs": float(lufs[-1]) if lufs else None, "onsets": on, "onsets_per_10s": round(len(on) / DUR * 10, 1),
             "tempo_bpm": round(60 * rate / lag) if strength > 0.3 else None, "beat_strength": round(strength, 2),
             "cuts_on_onset": f"{on_beat}/{len(cuts)}", "pauses": len(pauses),
             "mean_pause_s": round(float(np.mean(pauses)), 2) if pauses else 0.0}

# ---------- write ----------
thirds = [int(((lens > 0) & (np.array([s["start"] for s in shots]) >= DUR * a / 3) &
               (np.array([s["start"] for s in shots]) < DUR * (a + 1) / 3)).sum()) for a in range(3)]
broll = [s for s in shots if s["roll"] == "B"]
res = {"video": os.path.basename(src), "size": f"{W0}x{H0}", "fps": round(FPS, 3), "duration": round(DUR, 2),
       "shots": {"count": len(shots), "cuts_per_10s": round(len(cuts) / DUR * 10, 2), "median_len": round(float(np.median(lens)), 2),
                 "mean_len": round(float(lens.mean()), 2), "shortest": round(float(lens.min()), 2), "longest": round(float(lens.max()), 2),
                 "first_cut": cuts[0] if cuts else None, "shots_by_third": thirds},
       "motion": {"moves": {m: sum(s["move"] == m for s in shots) for m in sorted({s["move"] for s in shots})},
                  "punch_ins": punches},
       "broll": {"share": round(sum(s["len"] for s in broll) / DUR, 2), "count": len(broll),
                 "mean_len": round(float(np.mean([s["len"] for s in broll])), 2) if broll else 0.0,
                 "at": [[s["start"], s["end"]] for s in broll]},
       "audio": audio, "shot_list": shots}
json.dump(res, open(os.path.join(out, "analysis.json"), "w"), indent=1, default=float)
sh, mo, br = res["shots"], res["motion"], res["broll"]
print(f"{res['video']}: {res['size']} {res['fps']} fps, {res['duration']} s")
print(f"shots: {sh['count']}, {sh['cuts_per_10s']} cuts/10 s, median {sh['median_len']} s ({sh['shortest']}-{sh['longest']}), "
      f"first cut {sh['first_cut']} s, shots per third {sh['shots_by_third']}")
print(f"motion: {mo['moves']}, punch-ins without a cut: {len(mo['punch_ins'])}")
print(f"b-roll: {br['count']} shots, {int(br['share'] * 100)}% of the time, mean {br['mean_len']} s")
if audio:
    print(f"audio: {audio['lufs']} LUFS, {audio['onsets_per_10s']} onsets/10 s, tempo {audio['tempo_bpm'] or 'none steady'} "
          f"(strength {audio['beat_strength']}), cuts on an onset {audio['cuts_on_onset']}, {audio['pauses']} pauses "
          f"(mean {audio['mean_pause_s']} s)")
print(f"-> {out}/analysis.json, shots.jpg, hook.jpg, stills/")
