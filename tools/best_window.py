"""Pick the most engaging 15-30 s window of a clip from its transcript and loudness.

Usage: python3 best_window.py clip.mp4 words.json [min_s max_s]
Prints JSON {start, end, score, text}. Windows start at a segment start and end
at a segment end (+0.6 s), so no sentence is cut in half.
"""
import json, re, subprocess, sys
import numpy as np

HYPE = re.compile(r"\b(no way|no shot|oh my (god|gosh)|insane|crazy|nuts|wow|what the|yo+|holy|sick|"
                  r"mind ?blowing|revolutionary|craziest|incredible|i need|gotta get|it works|"
                  r"too smart|intelligent|actually|unbelievable|whoa)\b", re.I)
TOPIC = re.compile(r"\b(gemini|translat\w*|language|french|swedish|korean|japanese|vietnamese|spanish|"
                   r"glasses|eyewear|frames|conversation)\b", re.I)

clip, wpath = sys.argv[1], sys.argv[2]
lo, hi = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (15.0, 30.0)
segs = [s for s in json.load(open(wpath)) if s["words"]]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                           capture_output=True, text=True).stdout)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                     capture_output=True).stdout
a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
rms = np.array([np.sqrt(np.mean(a[i:i + 4000] ** 2)) + 1e-9 for i in range(0, len(a) - 4000, 4000)])  # per 0.5 s
loud = (20 * np.log10(rms) - np.median(20 * np.log10(rms))).clip(0, 20)


def seg_score(s):
    t = s["text"]
    return 3 * len(HYPE.findall(t)) + 2 * len(TOPIC.findall(t)) + (2 if s.get("lang", "en") != "en" else 0)


best = None
for i, s in enumerate(segs):
    for j in range(i, len(segs)):
        st, en = max(0.0, s["start"] - 0.2), min(dur, segs[j]["end"] + 0.6)
        if en - st > hi: break
        if en - st < lo: continue
        sc = sum(seg_score(x) for x in segs[i:j + 1])
        sc += loud[int(st * 2):int(en * 2)].mean() * 0.8                    # energy
        sc += 1.5 * sum(seg_score(x) for x in segs[max(i, j - 1):j + 1])     # strong ending (payoff)
        sc -= 0.15 * (en - st)                                                # prefer shorter
        if best is None or sc > best[0]:
            best = (sc, st, en, " ".join(x["text"] for x in segs[i:j + 1]))
if best is None:
    best = (0, 0.0, dur, " ".join(x["text"] for x in segs))
print(json.dumps({"start": round(float(best[1]), 2), "end": round(float(best[2]), 2), "score": round(float(best[0]), 1), "text": best[3]}))
