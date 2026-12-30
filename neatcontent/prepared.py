"""Render Inside neatlogs from private, pre-recorded assets. No network or model calls here."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont


SCENES = (
    ("Slack request", "Shyam sends the camera inside.", 288),
    ("Inside neatlogs", "Tanisha, Niketan and the loading wheel.", 672),
    ("Incidents", "Ajay reports the bug. Aadarsh calls in Abhinav and Rajdeep.", 480),
    ("Experiments", "Shyam tests both versions on the same trace.", 384),
    ("Recovery", "One incident. No duplicates. Ajay checks the fix.", 312),
    ("Launch", "Akshay checks that it’s live. Pull back into Slack.", 120),
)
PREFIX = sum(s[2] for s in SCENES) + 190  # 24 fps, includes the Slack pullback
ENDING = {"running": (32, "Still Loading"), "break": (168, "Water Break")}
LOGO = 18


def frames(ending):
    return PREFIX + ENDING[ending][0] + LOGO


def plan(ending):
    timeline = []
    start = 0
    for name, _, length in SCENES:
        seconds = start // 24
        timeline.append(f"`{seconds // 60}:{seconds % 60:02d}`  {name}")
        start += length
    last = "Paras is still running." if ending == "running" else "Paras stops for water."
    secs = round(frames(ending) / 24)
    return (f"*Inside neatlogs*  ·  {secs//60}:{secs%60:02d}  ·  Prepared scenes\n"
            + "    ".join(timeline[:3]) + "\n" + "    ".join(timeline[3:])
            + f"\n`1:34`  Back to Slack. {last}\n"
            "Reply *Make it* to render or *Change* to switch the ending.")


def storyboard(folder, target):
    board = Image.new("RGB", (1440, 664), "#11141a")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(24)
    for i, (title, _, _) in enumerate(SCENES):
        x, y = (i % 3) * 480, (i // 3) * 332
        with Image.open(folder / f"scene{i+1}.jpg") as im:
            board.paste(im.resize((480, 270)), (x, y))
        draw.text((x+19, y+286), f"{i+1:02}   {title}", font=font, fill="#fff1dc")
    board.save(target, quality=90)


def combine_audio(folder, ending, dest):
    with wave.open(str(dest), "wb") as track:
        track.setparams((2, 2, 48000, 0, "NONE", ""))
        for stem, length in (("mix", PREFIX), (ending, ENDING[ending][0]), ("logo", LOGO)):
            with wave.open(str(folder / (stem + ".wav"))) as part:
                if part.getparams()[:4] != (2, 2, 48000, length * 2000):
                    raise ValueError(f"Unexpected audio format or length for {stem}")
                track.writeframes(part.readframes(length * 2000))


def captions(original, ending):
    if ending == "running":
        return original
    head, _, last = original.strip().rpartition("\n\n")
    if "Still loading!" not in last or not head:
        raise ValueError("Missing original ending cue")
    number = last.splitlines()[0]
    return f"{head}\n\n{number}\n00:01:44,580 --> 00:01:45,880\nThank you, bhai.\n"


def verify(file, expected):
    # Decode all frames and both media streams before sending a file to Slack.
    check = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "4",
                            "-i", str(file), "-map", "0:v:0", "-map", "0:a:0", "-progress",
                            "pipe:1", "-f", "null", "-"], capture_output=True, text=True,
                           check=True, timeout=240)
    data = dict(line.split("=", 1) for line in check.stdout.splitlines() if "=" in line)
    if int(data.get("frame", 0)) != expected or abs(int(data["out_time_us"]) / 1e6 - expected / 24) > .08:
        raise ValueError("Frame count or duration does not match the project")


def render(folder: Path, ending: str, notify=lambda _: None) -> Path:
    """The variant is an enum. Slack input can never supply a filename or FFmpeg option."""
    total = frames(ending)
    folder = folder.resolve(strict=True)
    stems = [f"scene{i}" for i in range(1, len(SCENES)+1)] + ["slack", ending, "logo"]
    for name in stems:
        clip = folder / (name + ".mp4")
        if clip.is_symlink() or not clip.is_file() or not clip.stat().st_size:
            raise ValueError(f"Missing scene: {name}")
    title = "Inside neatlogs — " + ENDING[ending][1]
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        work = Path(temp)
        notify("Syncing the voice, music and captions")
        combine_audio(folder, ending, work / "mix.wav")
        (work / "captions.srt").write_text(captions((folder / "original.srt").read_text(), ending))
        # Hard links let the concat demuxer use safe, relative filenames without duplicating media.
        for name in stems:
            os.link(folder / (name + ".mp4"), work / (name + ".mp4"))
        (work / "shots").write_text("".join(f"file {name}.mp4\n" for name in stems))
        notify("Assembling the scenes and the Slack reveal")
        result = work / "render.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "concat", "-safe", "1",
                        "-i", "shots", "-i", "mix.wav", "-i", "captions.srt", "-map", "0:v:0",
                        "-map", "1:a:0", "-map", "2:s:0", "-c:v", "copy", "-c:a", "aac",
                        "-b:a", "256k", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
                        "-metadata", "title=" + title, "-disposition:s:0", "0", "-movflags",
                        "+faststart", result.name], cwd=work, check=True, timeout=240)
        notify(f"Checking all {total:,} frames and the audio")
        verify(result, total)
        return result.replace(folder / ("inside-neatlogs-" + ending + ".mp4"))
