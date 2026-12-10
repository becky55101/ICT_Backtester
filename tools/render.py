"""Render vertical 9:16 captioned clips.

Layout (top to bottom): face cam (full width) -> caption band -> full gameplay
frame (uncropped, 16:9) on a blurred fill of the stream.

Usage: python3 render.py config.json
config.json:
{
  "vod": "path/to/vod.mp4",
  "words": "path/to/words.json",          # from transcribe.py
  "out": "path/to/output_dir",
  "cam": [x, y, w, h],                    # face cam crop in source pixels
  "clips": [["01_name", start_s, end_s], ...]
}
"""
import json, os, subprocess, sys

W, H, CAP_BAND = 1080, 1920, 190
cfg = json.load(open(sys.argv[1]))
os.makedirs(cfg["out"], exist_ok=True)
words = [w for s in json.load(open(cfg["words"])) for w in s["words"]]

cx, cy, cw, ch = cfg["cam"]
cam_h = round(W * ch / cw / 2) * 2
game_h = round(W * 9 / 16 / 2) * 2
top = (H - (cam_h + CAP_BAND + game_h)) // 2
cam_y, cap_y, game_y = top, top + cam_h + CAP_BAND // 2, top + cam_h + CAP_BAND


def ts(t):
    h, r = divmod(max(t, 0), 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


HEADER = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,76,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

for name, a, b in cfg["clips"]:
    ws = [w for w in words if w["s"] >= a and w["e"] <= b + 0.5]
    lines, chunk = [], []
    for w in ws:  # up to 3 words per caption, split on pauses
        if chunk and (len(chunk) == 3 or w["s"] - chunk[-1]["e"] > 0.6):
            lines.append(chunk); chunk = []
        chunk.append(w)
    if chunk:
        lines.append(chunk)
    ass = HEADER
    for i, c in enumerate(lines):
        st = c[0]["s"] - a
        en = (min(c[-1]["e"] + 0.3, lines[i + 1][0]["s"]) if i + 1 < len(lines) else c[-1]["e"] + 0.6) - a
        txt = " ".join(x["w"].strip() for x in c).upper()
        ass += f"Dialogue: 0,{ts(st)},{ts(en)},Cap,,0,0,0,,{{\\pos({W // 2},{cap_y})}}{txt}\n"
    sub = os.path.join(cfg["out"], f"{name}.ass")
    open(sub, "w").write(ass)
    fc = (
        "[0:v]split=3[v1][v2][v3];"
        f"[v1]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.3[bg];"
        f"[v2]crop={cw}:{ch}:{cx}:{cy},scale={W}:{cam_h}[cam];"
        f"[v3]scale={W}:{game_h}[game];"
        f"[bg][cam]overlay=0:{cam_y}[t1];[t1][game]overlay=0:{game_y}[t2];"
        f"[t2]subtitles={sub}[out]"
    )
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", cfg["vod"],
                    "-filter_complex", fc, "-map", "[out]", "-map", "0:a", "-r", "30",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", os.path.join(cfg["out"], f"{name}.mp4")], check=True)
    print("done", name, b - a, "s")
