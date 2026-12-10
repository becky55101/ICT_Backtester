import json, sys, wave
import numpy as np
from faster_whisper import WhisperModel

d = sys.argv[1]
# Loudness per second (RMS dB)
w = wave.open(f"{d}/audio.wav")
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
sr = w.getframerate()
n = len(a) // sr
rms = [float(20 * np.log10(np.sqrt(np.mean(a[i*sr:(i+1)*sr] ** 2)) + 1e-9)) for i in range(n)]
json.dump(rms, open(f"{d}/rms.json", "w"))

m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
segs, _ = m.transcribe(a, word_timestamps=True, vad_filter=True)
out = []
with open(f"{d}/transcript.txt", "w") as f:
    for s in segs:
        out.append({"start": s.start, "end": s.end, "text": s.text.strip(),
                    "words": [{"s": x.start, "e": x.end, "w": x.word} for x in s.words]})
        mm, ss = divmod(int(s.start), 60)
        f.write(f"[{mm:02d}:{ss:02d}] {s.text.strip()}\n")
        f.flush()
json.dump(out, open(f"{d}/words.json", "w"))
print("segments", len(out))
