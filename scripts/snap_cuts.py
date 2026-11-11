"""Word-level cut plan: snap each keep range to the quietest frame near its edges (walk-and-talk clips rarely
pause, so fillers and retakes have to be cut between words, not at silences).

Usage: snap_cuts.py <work> <fps> "s-e,s-e,..."   (source seconds, from transcript.json word times)
Writes <work>/segments.json for claude-shorts' render_cut.py / words_on_cut.py and prints each edge's level
(fraction of peak; under ~0.15 is fine, higher means the cut lands in speech: move the edge a word).
"""
import json, math, os, struct, sys, wave

work, fps_s, spec = sys.argv[1], sys.argv[2], sys.argv[3]
n_, d_ = (fps_s.split("/") + ["1"])[:2]; fps = float(n_) / float(d_)
w = wave.open(os.path.join(work, "audio.wav")); sr = w.getframerate(); n = w.getnframes()
s = struct.unpack(f"<{n}h", w.readframes(n)); win = int(sr * 0.02)


def rms(t):
    k = int(t * sr); seg = s[max(0, k - win // 2):k + win // 2]
    return math.sqrt(sum(x * x for x in seg) / max(1, len(seg)))


peak = max(rms(i / 100) for i in range(0, int(n / sr * 100), 5)) or 1


def snap(lo, hi):
    best = min(range(round(lo * fps), round(hi * fps) + 1), key=lambda f: rms(f / fps))
    return best, rms(best / fps) / peak


out, worst = [], 0
ranges = [tuple(float(x) for x in r.split("-")) for r in spec.split(",")]
for k, (a, b) in enumerate(ranges):
    sf, la = snap(a - 0.14, a + 0.02); ef, lb = snap(b - 0.02, b + 0.14)
    out.append({"start": round(sf / fps, 4), "end": round(ef / fps, 4), "sf": sf, "ef": ef, "chunks": []})
    flag = "  <- loud" if max(la, lb) > 0.15 else ""
    # whisper often ends a word early ("Hotel" at 7.25-7.38 after a 7.24 end): speech right after the cut means a
    # clipped last word (or a filler that follows it): listen to the numbers and extend the end if it is the word
    tail = max(rms(ef / fps + i / 100) for i in range(2, 32)) / peak
    joined = k + 1 < len(ranges) and ranges[k + 1][0] - b < 0.35  # next range carries on right here: not a clip
    if tail > 0.3 and not joined: flag += f"  <- speech {tail:.2f} right after the end: last word clipped?"
    worst = max(worst, la, lb)
    print(f"{a:6.2f}->{sf / fps:6.2f} ({la:.2f})   {b:6.2f}->{ef / fps:6.2f} ({lb:.2f}){flag}")
json.dump(out, open(os.path.join(work, "segments.json"), "w"), indent=1)
tot = sum(x["ef"] - x["sf"] for x in out)
print(f"{len(out)} pieces -> {tot / fps:.1f}s, loudest edge {worst:.2f}")
