"""Transcribe short clips with word timestamps, handling mixed languages.

Usage: python3 transcribe_clips.py out_dir clip1.mp4 [clip2.mp4 ...]
Writes out_dir/<clip name>.words.json in the format render.py reads
([{start, end, text, lang, words: [{s, e, w}]}]). English speech is transcribed
as-is. Segments in another language are translated to English and tagged with
that language, so render.py can caption the other side of a conversation.
"""
import json, os, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

SR = 16000
out_dir, clips = sys.argv[1], sys.argv[2:]
os.makedirs(out_dir, exist_ok=True)
model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)


def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def words_of(seg, offset=0.0):
    return [{"s": round(w.start + offset, 2), "e": round(w.end + offset, 2), "w": w.word} for w in seg.words]


for path in clips:
    name = os.path.splitext(os.path.basename(path))[0]
    dest = os.path.join(out_dir, f"{name}.words.json")
    if os.path.exists(dest):
        continue
    audio = load_audio(path)
    segs, _ = model.transcribe(audio, language="en", word_timestamps=True, vad_filter=True,
                               condition_on_previous_text=False)
    out = []
    for s in segs:
        a, b = int(s.start * SR), int(s.end * SR)
        lang = "en"
        if b - a > SR:  # check the language of segments longer than a second
            lang, prob, _ = model.detect_language(audio[a:b])
            if lang != "en" and prob < 0.6:
                lang = "en"
        if lang == "en":
            out.append({"start": s.start, "end": s.end, "text": s.text.strip(), "lang": "en", "words": words_of(s)})
            continue
        tsegs, _ = model.transcribe(audio[a:b], task="translate", language=lang, word_timestamps=True)
        for t in tsegs:
            out.append({"start": t.start + s.start, "end": t.end + s.start, "text": t.text.strip(),
                        "lang": lang, "words": words_of(t, s.start)})
    json.dump(out, open(dest, "w"), indent=0)
    print(name, len(out), sorted({o["lang"] for o in out}), flush=True)
