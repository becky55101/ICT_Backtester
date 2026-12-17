# Stream clipping defaults

When the user gives a VOD (Twitch/YouTube link or an uploaded file), do this
without asking again:

0. **Prioritize gaming clips** — prefer gameplay moments (clutches, kills,
   fails, rage, big wins) over just-chatting/reaction segments.
1. **Find the highlights** — the user does not supply timestamps. Pick the
   clip-worthy moments yourself (audio energy spikes, transcript keywords and
   funny/hype lines, chat-activity bursts if a chat log is available). List the
   chosen moments with timestamps and a one-line reason for each.
   When the user asks for **psychological clips**, transcribe the whole VOD
   (chunked, 10 min at a time) and pick by content, not loudness: curiosity
   gaps, moral dilemmas, relatable anxiety or self-sabotage (e.g. sunk cost),
   hot takes, mind games and story twists with a payoff.
2. **Vertical 9:16, stacked** — export every clip as 1080x1920: face cam
   (cropped from the stream, full width) sitting directly on top of the **full,
   uncropped gameplay** (16:9, 1080 wide), no gap between them; the block is
   centered on a dark blurred copy of the stream. (`"layout": "stacked"`, the
   render.py default. The older `"fill"` layout crops gameplay to fill the frame.)
   Find the face cam position from sample frames **for each clip**: it varies
   between VODs and can move mid-stream (e.g. lobby vs. in-game layouts).
   **IRL streams** (no face cam / gameplay split): use `"layout": "irl"` — the
   full uncropped video centered on the blurred background, no cropping, title
   above it, captions on its bottom edge. Pick IRL highlights mainly from the
   transcript (funny lines, arguments, reactions) plus loudness spikes.
3. **Captions** — transcribe with Whisper and burn the subtitles into each clip,
   placed on the seam between face cam and gameplay (just above the gameplay).
   Style: heavy white all-caps text (Inter Black, black outline), up to 3 words
   at a time, with the word being spoken highlighted yellow.
4. **Title** — write a short, hooky all-caps title per clip (e.g. "THEY LOST
   $300K IN VEGAS. RON LOST $300") and pass it as the 4th item of the clip in
   the render config. It renders as a white rounded box with heavy black text
   (Inter Black), 1–2 lines, just above the face cam. No emoji (font lacks them).

## Environment notes

- Use the "Stream clipper (Twitch + YouTube)" cloud environment; Twitch VODs
  download fine. **YouTube does not work from this cloud machine**: YouTube
  answers "Sign in to confirm you're not a bot" for data-center IPs (it also
  needs *.googlevideo.com allowed and a JS runtime for yt-dlp). Ask for the
  Twitch/Kick VOD of the same stream, an uploaded file, or a connected
  computer instead. Don't ask for the user's YouTube cookies.
- Scripts: `tools/hls_cut.py` cuts VOD sections (yt-dlp `--download-sections`
  fails here: ffmpeg cannot open Twitch HLS through the proxy). Twitch may serve
  a VOD from a new `*.cloudfront.net` host: add that exact host to the environment.
- `tools/transcribe.py <dir>` (needs `<dir>/audio.wav`, 16 kHz mono)
  and `tools/render.py <config.json>`.
- Tools: `ffmpeg` is preinstalled; install `yt-dlp` and `faster-whisper` with pip.
- Only download VODs the user owns or has permission to clip.
- **Saving work:** after each batch, upload a rebuild manifest
  (`<streamer>_<vodid>.json`: VOD URL, absolute clip times, titles, cam crops,
  layout, word timestamps) to the user's Google Drive folder "Stream Clips"
  (id `1uYJHecUc5zeASId7guGt0XkIQisuQ_6H`). The Drive connector rejects files
  over ~7 MB, so finished videos can't be uploaded there; clips are rebuilt
  from the manifests by re-downloading the sections from Twitch.
- **Ranking videos (planned):** blind-ranking compilations (numbered list at
  top, clips play below, each gets placed in a slot) built from our own clips,
  re-rendered from the raw sections. Waiting on the user's reference image.

## Sponsored campaigns (ClipFarm etc.)

- Campaigns supply pre-cut clips (e.g. a Dropbox folder) and a brief: use only
  that footage, and copy on-screen lines and post captions exactly from the
  approved lists (`tools/campaigns/<campaign>.json`). Banned words in the brief
  are enforced by `BANNED`/`clean_tokens` in render.py.
- Shorten long clips to their best 15–30 s with `tools/best_window.py`
  (hook in the first 2 s); transcribe with `tools/transcribe_clips.py`
  (translates non-English speech, shown light blue).
- Joe Bartolozzi clips: `"layout": "philo"` (black background, full 16:9 stream
  centered, no title, plain yellow sentence-case captions). Other streamers keep
  the defaults above.
- Campaign look: `"layout": "clean"` — blurred background (`"bg": "black"` for plain black), plain white title in
  original case above a large cropped video, one-word captions. Titles must stay
  below TikTok's top bar (y >= 240).
- Write a posting sheet (file, length, on-screen line, post caption, notes) and
  upload it to the Drive "Stream Clips" folder.
