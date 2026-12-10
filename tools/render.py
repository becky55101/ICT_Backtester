"""Render vertical 9:16 captioned clips.

Layout (top to bottom, fills the whole 1080x1920 frame): face cam (full width)
-> gameplay filling the rest (sides cropped, centered). Captions sit on the
seam between them, just above the gameplay.

Usage: python3 render.py config.json
config.json:
{
  "vod": "path/to/vod.mp4",
  "words": "path/to/words.json",          # from transcribe.py
  "out": "path/to/output_dir",
  "cam": [x, y, w, h],                    # face cam crop in source pixels
  "game_center_x": 960,                   # optional: horizontal center of the gameplay crop
  "layout": "stacked",                    # "stacked" (default) or "fill": face cam directly on
                                          #   top of the full uncropped gameplay, block centered
                                          #   on a blurred background
  "clips": [["01_name", start_s, end_s], ...]
}
"""
import json, os, subprocess, sys

W, H = 1080, 1920
cfg = json.load(open(sys.argv[1]))
os.makedirs(cfg["out"], exist_ok=True)
words = [w for s in json.load(open(cfg["words"])) for w in s["words"]]

cx, cy, cw, ch = cfg["cam"]
cam_h = round(W * ch / cw / 2) * 2
game_h = H - cam_h
crop_w = round(1080 * W / game_h / 2) * 2  # source width that fills W x game_h from 1080-tall source
gcx = cfg.get("game_center_x", 960)
crop_x = min(max(gcx - crop_w // 2, 0), 1920 - crop_w)
layout = cfg.get("layout", "stacked")
if layout == "stacked":
    game_h = round(W * 9 / 16 / 2) * 2
    top = (H - cam_h - game_h) // 2
    cap_y = top + cam_h
else:
    cap_y = cam_h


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
    if layout == "stacked":
        fc = (
            "[0:v]scale=1920:1080,split=3[v0][v1][v2];"
            f"[v0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.3[bg];"
            f"[v1]crop={cw}:{ch}:{cx}:{cy},scale={W}:{cam_h}[cam];"
            f"[v2]scale={W}:{game_h}[game];"
            f"[cam][game]vstack[blk];[bg][blk]overlay=0:{top},setsar=1[t];"
            f"[t]subtitles={sub}[out]"
        )
    else:
      fc = (
        "[0:v]scale=1920:1080,split=2[v1][v2];"
        f"[v1]crop={cw}:{ch}:{cx}:{cy},scale={W}:{cam_h}[cam];"
        f"[v2]crop={crop_w}:1080:{crop_x}:0,scale={W}:{game_h}[game];"
        f"[cam][game]vstack,setsar=1[t];"
        f"[t]subtitles={sub}[out]"
    )
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", cfg["vod"],
                    "-filter_complex", fc, "-map", "[out]", "-map", "0:a", "-r", "30",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", os.path.join(cfg["out"], f"{name}.mp4")], check=True)
    print("done", name, b - a, "s")
