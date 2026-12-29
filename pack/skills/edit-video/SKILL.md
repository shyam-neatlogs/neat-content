---
name: edit-video
description: End-to-end editor for raw footage, audio or an idea: analyse, plan, cut silences and retakes, enhance audio, caption, add B-roll, grade, cover, render the 9:16 Reel and write the caption. Use when the user hands over footage or says edit this, make this a reel, or full edit.
---

# /edit-video

1. Inventory inputs (`ffmpeg -i`), transcribe with faster-whisper (word timestamps; `language` te/hi/en or auto).
2. Write `work/EDIT-PLAN.md`: hook (first 2 s), beats, cuts, B-roll slots, captions style, music/SFX cues, length target 30-60 s. Show the plan briefly, then proceed unless the user objects.
3. Run in order: `/remove-noise` → `/enhance-audio` → silence/retake cut (auto-editor `--margin 0.15s` + transcript-based retake removal) → `/vertical-shorts` reframe (mediapipe face track) → `/add-broll` → `/color-grade` → `/auto-caption` → `/beat-sync` music + earshot SFX → render → `/generate-thumbnail` → `/video-qa`.
4. Write caption + hashtags with `/ig-caption` and run `/ig-human` on it.
5. Deliver: final MP4, cover, caption file. Ask before publishing (`/publish-reel`).

## Studio defaults (shared by all media commands)
- Python media env: `~/claude-media/venv/bin/python` (faster-whisper, demucs, DeepFilterNet `df`, mediapipe, opencv, scenedetect, moviepy 2, librosa, pyloudnorm, pillow). CLIs in `~/claude-media/venv/bin/`: `auto-editor`, `scenedetect`, `demucs`, `yt-dlp`. Sound effects: `earshot` (base install; its listen/describe features need torch 2.6 and are unavailable on this Intel Mac).
- ffmpeg: `~/.local/bin/ffmpeg` (7.1, libass, x264/x265, `h264_videotoolbox`). If `ffprobe` is missing, read stream info with `ffmpeg -hide_banner -i FILE` instead and say so.
- Engines: HyperFrames (`/hyperframes`, HTML + GSAP, CLI pinned 0.10.31) or Remotion (`remotion-*` skills) for motion graphics; plain ffmpeg/moviepy for cut-and-caption jobs. Pick one per project.
- Voices (ElevenLabs, key in `~/.elevenlabs_env`): see the reel-voices memory. Other keys go in `~/claude-media/keys/keys.env` (PEXELS_API_KEY, PIXABAY_API_KEY). Never print keys or ask for them in chat.
- Reel export: 1080x1920, 9:16, H.264 High (libx264, CRF 17-18, `-pix_fmt yuv420p`, bt709 tv range), 30 fps, AAC 48 kHz stereo 192k, `-movflags +faststart`, loudness -14 LUFS / -1.5 dBTP. Use `h264_videotoolbox` only for quick previews.
- Telugu/Hindi text renders with "Kohinoor Telugu" / "Kohinoor Devanagari" (macOS system fonts). Keep text inside the Reel safe zone: y 230-1440, right 230 px clear.
- Look professional: motivated cuts on speech beats, J/L cuts, no idle wobble, captions as an overlay, one accent colour, real proof on screen. Never invent numbers.
- Never publish, post, DM, buy, or spend API credits beyond the task without the user's explicit yes. Disclose AI-generated people/voices with Instagram's AI label.
- Work in a project folder: `raw/`, `work/`, `exports/`. Finish every render with `/video-qa`.
