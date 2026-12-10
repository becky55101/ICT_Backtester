# Stream clipping defaults

When the user gives a VOD (Twitch/YouTube link or an uploaded file), do this
without asking again:

1. **Find the highlights** — the user does not supply timestamps. Pick the
   clip-worthy moments yourself (audio energy spikes, transcript keywords and
   funny/hype lines, chat-activity bursts if a chat log is available). List the
   chosen moments with timestamps and a one-line reason for each.
2. **Vertical 9:16** — export every clip as 1080x1920.
3. **Captions** — transcribe with Whisper and burn the subtitles into each clip.

## Environment notes

- Use the "Stream clipper (Twitch + YouTube)" cloud environment; it allows the
  Twitch and YouTube hosts. YouTube video data comes from `*.googlevideo.com`,
  which the user must allow in Settings if a download is refused.
- Tools: `ffmpeg` is preinstalled; install `yt-dlp` (and Whisper) with pip.
- Only download VODs the user owns or has permission to clip.
