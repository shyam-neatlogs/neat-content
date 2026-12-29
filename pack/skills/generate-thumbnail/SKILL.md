---
name: generate-thumbnail
description: Make a Reel cover / thumbnail: best frame + bold hook text, 1080x1920 and a 1080x1350 grid-safe crop. Use when a cover, thumbnail or poster frame is needed.
---

# /generate-thumbnail

- Pick a sharp, expressive frame (OpenCV Laplacian sharpness + face present), or render a designed cover in HyperFrames.
- 3-5 word hook, high contrast, inside the centre 1080x1350 so the grid crop works. Export JPG q92.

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
