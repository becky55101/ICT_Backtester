"""Cut sections from a Twitch VOD by fetching its HLS chunks directly.

Use when yt-dlp --download-sections fails (ffmpeg cannot open Twitch HLS through
this machine's proxy). Usage:
  python3 hls_cut.py "$(yt-dlp -g -f 1080p60 <vod url>)" out_dir 2405-2470 4740-4806 ...
Writes out_dir/<a>-<b>.mp4 (absolute seconds into the VOD)."""
import sys, subprocess, urllib.request, os
url, out_dir = sys.argv[1], sys.argv[2]
ranges = [tuple(map(float, r.split("-"))) for r in sys.argv[3:]]
base = url.rsplit("/", 1)[0] + "/"
pl = urllib.request.urlopen(url).read().decode().splitlines()
segs, t = [], 0.0
for i, l in enumerate(pl):
    if l.startswith("#EXTINF:"):
        d = float(l[8:].split(",")[0]); segs.append((t, d, pl[i + 1])); t += d
for a, b in ranges:
    name = f"{int(a)}-{int(b)}"
    part = [s for s in segs if s[0] + s[1] > a and s[0] < b]
    raw = os.path.join(out_dir, name + ".ts")
    with open(raw, "wb") as f:
        for s in part:
            f.write(urllib.request.urlopen(base + s[2]).read())
    off = a - part[0][0]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(off), "-i", raw, "-t", str(b - a),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", "-b:a", "192k",
                    os.path.join(out_dir, name + ".mp4")], check=True)
    os.remove(raw); print("ok", name)
