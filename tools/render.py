"""Render vertical 9:16 captioned clips.

Layouts (1080x1920):
  stacked (default): face cam (full width) directly on top of the full,
    uncropped 16:9 gameplay; the block is centered on a blurred background.
  fill: face cam on top, gameplay cropped at the sides to fill the rest.
  philo: black background, the full 16:9 stream centered, no title, plain
    yellow sentence-case captions (up to 4 words) in the middle of the video.
  irl: no face cam; the full uncropped video centered on a blurred background,
    title above it, captions on its bottom edge.
  clean: blurred background ("bg": "black" for plain black); plain white title (original case, no box) at the
    top; the video cropped to 1080x980 below it (use "crop_center_x" to aim the
    crop); captions one white word at a time in the middle of the video.
Captions sit on the seam between face cam and gameplay.

Usage: python3 render.py config.json
config.json:
{
  "vod": "path/to/vod.mp4",
  "words": "path/to/words.json",          # from transcribe.py
  "out": "path/to/output_dir",
  "cam": [x, y, w, h],                    # face cam crop in source pixels
  "game_center_x": 960,                   # optional: horizontal center of the gameplay crop
  "layout": "stacked",                    # "stacked" (default), "fill", "irl" or "clean"
                                          #   (irl: no face cam; full video centered on blur)
  "clips": [["01_name", start_s, end_s, "OPTIONAL TITLE"], ...]
}
A title is drawn as a white rounded box with heavy black all-caps text
(Inter Black), wrapped to at most 2 lines, in the space above the face cam.
"""
import json, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

TITLE_FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
PLAIN_FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"


def plain_title_png(text, path, bottom, top_limit=240):
    """Plain white bold text on transparent, original case, centered, bottom-aligned at `bottom`.
    Never starts above `top_limit` (TikTok's top bar covers roughly the first 235 px)."""
    max_w = 1010
    for size in range(68, 36, -2):
        font = ImageFont.truetype(PLAIN_FONT, size)
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if font.getlength(trial) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur); cur = word
        lines.append(cur)
        line_h = int(size * 1.06)
        if (len(lines) <= 2 and all(font.getlength(l) <= max_w for l in lines)
                and bottom - line_h * len(lines) >= top_limit):
            break
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y0 = bottom - line_h * len(lines)
    for i, l in enumerate(lines):
        d.text((W // 2, y0 + i * line_h + line_h // 2), l, font=font, fill=(255, 255, 255, 255), anchor="mm")
    img.save(path)
    return path


def title_png(text, path, box_bottom):
    """White rounded box with black heavy text; returns path of a 1080x1920 transparent PNG."""
    if cfg.get("layout") == "clean":
        return plain_title_png(text, path, box_bottom)
    text, max_w = text.upper(), 960
    for size in range(72, 38, -2):
        font = ImageFont.truetype(TITLE_FONT, size)
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if font.getlength(trial) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur); cur = word
        lines.append(cur)
        if len(lines) <= 3 and all(font.getlength(l) <= max_w for l in lines):
            break
    line_h = int(size * 1.15)
    box_w = int(max(font.getlength(l) for l in lines)) + 80
    box_h = line_h * len(lines) + 44
    x0, y0 = (W - box_w) // 2, box_bottom - box_h
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=22, fill=(255, 255, 255, 255))
    for i, l in enumerate(lines):
        d.text((W // 2, y0 + 22 + i * line_h + line_h // 2), l, font=font, fill=(0, 0, 0, 255), anchor="mm")
    img.save(path)
    return path

W, H = 1080, 1920
cfg = json.load(open(sys.argv[1]))
os.makedirs(cfg["out"], exist_ok=True)
words = [dict(w, lang=s.get("lang", "en")) for s in json.load(open(cfg["words"])) for w in s["words"]]

BANNED = re.compile(r"\b(A\.?I\.?|AI'S|SMART ?GLASSES|AI ?GLASSES)\b", re.I)


CENSOR = re.compile(r"(F)UCK|(S)HIT|(B)ITCH|(N)IGG")


def clean_tokens(toks):
    """Brand-safe captions: never show "AI" or "smart glasses" (some campaigns reject them),
    and with "censor": true in the config, mask swear words."""
    if cfg.get("censor"):
        toks = [CENSOR.sub(lambda m: next(g for g in m.groups() if g) + "*" * (len(m.group(0)) - 1), t) for t in toks]
    out, i = [], 0
    while i < len(toks):
        t, nxt = toks[i], toks[i + 1] if i + 1 < len(toks) else ""
        core = re.sub(r"[^A-Z.']", "", t)
        if core in ("SMART", "AI") and re.sub(r"[^A-Z]", "", nxt).startswith("GLASSES"):
            out += ["INTELLIGENT", "EYEWEAR" + re.sub(r"[A-Z]", "", nxt)]; i += 2; continue
        if core in ("AI", "A.I.", "A.I", "AI'S"):
            t = re.sub(r"A\.?I\.?('S)?", "GEMINI", t)
        out.append(t); i += 1
    return out

cx, cy, cw, ch = cfg.get("cam", [0, 0, 16, 9])  # not used by the irl layout
cam_h = round(W * ch / cw / 2) * 2
game_h = H - cam_h
crop_w = round(1080 * W / game_h / 2) * 2  # source width that fills W x game_h from 1080-tall source
gcx = cfg.get("game_center_x", 960)
crop_x = min(max(gcx - crop_w // 2, 0), 1920 - crop_w)
layout = cfg.get("layout", "stacked")
if layout == "clean":
    game_h, top = 980, 380
    clean_cw = round(1080 * W / game_h / 2) * 2  # source width for a 1080x980 crop of the 1080-tall source
    ccx = cfg.get("crop_center_x", 960)
    clean_cx = min(max(ccx - clean_cw // 2, 0), 1920 - clean_cw)
    cap_y = top + game_h // 2 + 60  # middle of the video
    title_bottom = top - 10
elif layout == "philo":
    game_h = round(W * 9 / 16 / 2) * 2
    top = (H - game_h) // 2
    cap_y = top + game_h // 2  # middle of the video
    title_bottom = top - 30
elif layout == "irl":
    game_h = round(W * 9 / 16 / 2) * 2
    top = (H - game_h) // 2
    cap_y = top + game_h  # on the bottom edge of the video
    title_bottom = top - 30
elif layout == "stacked":
    game_h = round(W * 9 / 16 / 2) * 2
    top = (H - cam_h - game_h) // 2
    cap_y = top + cam_h
    title_bottom = top - 14
else:
    cap_y = cam_h
    title_bottom = 300  # fill layout: overlaps the top of the face cam


def ts(t):
    h, r = divmod(max(t, 0), 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


HEADER = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,78,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,5,40,40,0,1
Style: Philo,Inter Bold,52,&H0000C8FF,&H0000C8FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,5,40,40,0,1
Style: Word,Inter ExtraBold,72,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,2,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

for clip in cfg["clips"]:
    name, a, b = clip[:3]
    title = clip[3] if len(clip) > 3 else None
    if title and BANNED.search(title):
        sys.exit(f"title for {clip[0]} contains a banned term: {title}")
    ws = [w for w in words if w["s"] >= a and w["e"] <= b + 0.5]
    lines, chunk = [], []
    for w in ws:  # up to 3 words per caption, split on pauses
        if chunk and (len(chunk) == 3 or w["s"] - chunk[-1]["e"] > 0.6 or w["lang"] != chunk[-1]["lang"]):
            lines.append(chunk); chunk = []
        chunk.append(w)
    if chunk:
        lines.append(chunk)
    ass = HEADER
    if layout == "philo":  # plain yellow sentence-case captions, up to 4 words, no highlight
        lines, chunk = [], []
        for w in ws:
            if chunk and (len(chunk) == 4 or w["s"] - chunk[-1]["e"] > 0.6):
                lines.append(chunk); chunk = []
            chunk.append(w)
        if chunk:
            lines.append(chunk)
        for i, c in enumerate(lines):
            st = c[0]["s"] - a
            en = (min(c[-1]["e"] + 0.3, lines[i + 1][0]["s"]) if i + 1 < len(lines) else c[-1]["e"] + 0.6) - a
            ups = [x["w"].strip().upper() for x in c]
            # keep the spoken case; only words clean_tokens changed (masked swears) are re-cased
            txt = " ".join(ct.capitalize() if ct != u and x["w"].strip()[:1].isupper() else (ct.lower() if ct != u else x["w"].strip())
                           for ct, u, x in zip(clean_tokens(ups), ups, c))
            if en > st:
                ass += f"Dialogue: 0,{ts(st)},{ts(en)},Philo,,0,0,0,,{{\\pos({W // 2},{cap_y})}}{txt}\n"
        lines = []
    if layout == "clean":  # one word at a time, white (translated speech light blue)
        lines = []
        ups = [x["w"].strip().upper() for x in ws]
        cleaned = clean_tokens(ups)  # whole sequence, so "smart glasses" pairs are caught
        for k, x in enumerate(ws):
            st = x["s"] - a
            en = min(x["e"] + 0.25, ws[k + 1]["s"]) - a if k + 1 < len(ws) else x["e"] - a + 0.4
            if en <= st:
                continue
            tok = x["w"].strip() if cleaned[k] == ups[k] else cleaned[k].lower()
            col = "&HFFFFFF&" if x["lang"] == "en" else "&HFFD27F&"
            ass += f"Dialogue: 0,{ts(st)},{ts(en)},Word,,0,0,0,,{{\\pos({W // 2},{cap_y})\\c{col}}}{tok}\n"
    for i, c in enumerate(lines):
        st = c[0]["s"] - a
        en = (min(c[-1]["e"] + 0.3, lines[i + 1][0]["s"]) if i + 1 < len(lines) else c[-1]["e"] + 0.6) - a
        # one event per word: the word being said is yellow, the rest white
        toks = clean_tokens([x["w"].strip().upper() for x in c])
        base = "&HFFFFFF&" if c[0]["lang"] == "en" else "&HFFD27F&"  # other languages (translated): light blue
        for j, x in enumerate(c):
            ws_ = x["s"] - a if j else st
            we_ = c[j + 1]["s"] - a if j + 1 < len(c) else en
            if we_ <= ws_:
                continue
            txt = f"{{\\c{base}}}" + " ".join(f"{{\\c&H00E6FF&}}{t}{{\\c{base}}}" if k == j else t for k, t in enumerate(toks))
            ass += f"Dialogue: 0,{ts(ws_)},{ts(we_)},Cap,,0,0,0,,{{\\pos({W // 2},{cap_y})}}{txt}\n"
    sub = os.path.join(cfg["out"], f"{name}.ass")
    open(sub, "w").write(ass)
    if layout == "clean":
        fc = (
            (f"color=black:s={W}x{H}:r=30[bg];[0:v]scale=1920:1080[v2];"
             if cfg.get("bg") == "black" else
             "[0:v]scale=1920:1080,split=2[v0][v2];"
             f"[v0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.3[bg];")
            + f"[v2]crop={clean_cw}:1080:{clean_cx}:0,scale={W}:{game_h}[game];"
            f"[bg][game]overlay=0:{top}:shortest=1,setsar=1[t];"
            f"[t]subtitles={sub}[s]"
        )
    elif layout == "philo":
        fc = (
            f"color=black:s={W}x{H}:r=30[bg];"
            f"[0:v]scale={W}:{game_h}[game];"
            f"[bg][game]overlay=0:{top}:shortest=1,setsar=1[t];"
            f"[t]subtitles={sub}[s]"
        )
    elif layout == "irl":
        fc = (
            "[0:v]scale=1920:1080,split=2[v0][v2];"
            f"[v0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.3[bg];"
            f"[v2]scale={W}:{game_h}[game];"
            f"[bg][game]overlay=0:{top},setsar=1[t];"
            f"[t]subtitles={sub}[s]"
        )
    elif layout == "stacked":
        fc = (
            "[0:v]scale=1920:1080,split=3[v0][v1][v2];"
            f"[v0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.3[bg];"
            f"[v1]crop={cw}:{ch}:{cx}:{cy},scale={W}:{cam_h}[cam];"
            f"[v2]scale={W}:{game_h}[game];"
            f"[cam][game]vstack[blk];[bg][blk]overlay=0:{top},setsar=1[t];"
            f"[t]subtitles={sub}[s]"
        )
    else:
      fc = (
        "[0:v]scale=1920:1080,split=2[v1][v2];"
        f"[v1]crop={cw}:{ch}:{cx}:{cy},scale={W}:{cam_h}[cam];"
        f"[v2]crop={crop_w}:1080:{crop_x}:0,scale={W}:{game_h}[game];"
        f"[cam][game]vstack,setsar=1[t];"
        f"[t]subtitles={sub}[s]"
      )
    inputs = ["-ss", str(a), "-t", str(b - a), "-i", cfg["vod"]]
    if title and layout != "philo":  # philo: no title
        inputs += ["-i", title_png(title, os.path.join(cfg["out"], f"{name}.title.png"), title_bottom)]
        fc += ";[s][1:v]overlay=0:0[out]"
    else:
        fc += ";[s]null[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs,
                    "-filter_complex", fc, "-map", "[out]", "-map", "0:a", "-r", "30",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", os.path.join(cfg["out"], f"{name}.mp4")], check=True)
    print("done", name, b - a, "s")
