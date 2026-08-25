# AI Leadership Channel — Automated Pipeline

Fully automated pipeline for a YouTube channel about leadership theory and motivation for young
leaders. Every video is generated end-to-end with **$0 running cost**: no paid APIs, only local/open
tools plus the YouTube Data API (free, quota-based).

## How it works

1. A Claude Code scheduled task picks the next topic, writes a script (title, description, tags,
   narration broken into "beats", one image prompt per beat) to `state/current_script.json`.
2. `pipeline/run_pipeline.py` takes over and, fully locally:
   - generates voiceover per beat with [Piper TTS](https://github.com/rhasspy/piper) (open source)
   - generates one AI image per beat with local Stable Diffusion (SDXL-Turbo, runs on Apple Silicon GPU)
   - assembles everything with `ffmpeg` (Ken Burns pan/zoom on the images, burned-in captions,
     background music mixed under the voiceover)
   - generates a thumbnail
   - uploads the finished video to YouTube via the YouTube Data API

## One-time setup

1. **ffmpeg** — already installed via Homebrew.
2. **Python deps** — `venv/` already created and `requirements.txt` installed.
3. **YouTube OAuth**:
   - In [Google Cloud Console](https://console.cloud.google.com/), create/select a project, enable
     "YouTube Data API v3", then create OAuth client credentials of type **Desktop app**.
   - Download the client secret JSON and save it as `models/youtube_client_secret.json`.
   - Copy `.env.example` to `.env` (already points at that path by default).
   - The first time `run_pipeline.py` uploads a video, a browser window opens for you to grant
     access once. After that, a refresh token is cached at `models/youtube_token.json` and no
     further manual login is needed.
4. **Background music** — download 1-2 royalty-free tracks (e.g. from the
   [YouTube Audio Library](https://www.youtube.com/audiolibrary) or [Pixabay Music](https://pixabay.com/music/))
   and drop the `.mp3` files into `assets/music/`. If this folder is empty, videos are produced
   without background music.
5. **Piper voice model / SDXL-Turbo weights** — downloaded automatically, once, the first time you
   run the TTS/image modules (cached under `models/` and the Hugging Face cache respectively).

## Running one video manually

```bash
./venv/bin/python3 -m pipeline.run_pipeline --type short
./venv/bin/python3 -m pipeline.run_pipeline --type long
```

By default this reads `state/current_script.json`. Pass `--script path/to/file.json` to use a
different script file.

### Script JSON format

```json
{
  "topic": "servant leadership",
  "title": "Why the Best Leaders Serve First",
  "description": "...",
  "tags": ["leadership", "young leaders", "servant leadership"],
  "beats": [
    {"text": "Narration for this beat...", "image_prompt": "a description for the AI image"},
    ...
  ]
}
```

## Cost & quota

- **Per-video cost: $0.** Script generation happens inside your existing Claude Code session; TTS,
  image generation, and video assembly all run locally.
- YouTube's free upload quota (10,000 units/day, 1,600 units per upload) supports far more uploads
  per day than any sane posting cadence.

## Safety valve: `AUTO_PUBLISH`

Set `AUTO_PUBLISH=false` in `.env` to upload videos as **unlisted** instead of public, so you can
review before they go live. Default is `true` (fully automatic, matching the "zero manual input"
goal) — but YouTube does have policies against low-effort mass-produced ("inauthentic") content, so
occasional spot-checks of the channel are worth doing even with this on.

## Recurring schedule

Once you've manually verified a short and a long video end-to-end (including a real YouTube
upload), set up a recurring Claude Code scheduled task whose prompt tells Claude to:
1. Pick the next unused topic (see `state/topics_used.json`) within the "leadership theory and
   motivation for young leaders" niche.
2. Write a script to `state/current_script.json` in the format above.
3. Run `./venv/bin/python3 -m pipeline.run_pipeline --type short` (or `long`).

Suggested default cadence: 3 Shorts/week + 1 long-form video/week, as two separate scheduled tasks.
