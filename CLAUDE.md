# Stream clipping defaults

When the user gives a VOD (Twitch/YouTube link or an uploaded file), do this
without asking again:

0. **Prioritize gaming clips** — prefer gameplay moments (clutches, kills,
   fails, rage, big wins) over just-chatting/reaction segments.
1. **Find the highlights** — the user does not supply timestamps. Pick the
   clip-worthy moments yourself (audio energy spikes, transcript keywords and
   funny/hype lines, chat-activity bursts if a chat log is available). List the
   chosen moments with timestamps and a one-line reason for each.
2. **Vertical 9:16** — export every clip as 1080x1920, laid out top to bottom:
   face cam (cropped from the stream, full width) → captions → the **full
   gameplay frame, uncropped** (16:9 scaled to 1080 wide) → blurred fill.
   Find the face cam position from sample frames **for each clip**: it varies
   between VODs and can move mid-stream (e.g. lobby vs. in-game layouts).
3. **Captions** — transcribe with Whisper and burn the subtitles into each clip,
   placed in the band just above the gameplay, never over it.

## Environment notes

- Use the "Stream clipper (Twitch + YouTube)" cloud environment; it allows the
  Twitch and YouTube hosts. YouTube video data comes from `*.googlevideo.com`,
  which the user must allow in Settings if a download is refused.
- Scripts: `tools/transcribe.py <dir>` (needs `<dir>/audio.wav`, 16 kHz mono)
  and `tools/render.py <config.json>`.
- Tools: `ffmpeg` is preinstalled; install `yt-dlp` and `faster-whisper` with pip.
- Only download VODs the user owns or has permission to clip.
