"""A cheap warning for generated lettering. Never apply this to real product footage."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from PIL import Image, ImageChops

SIZE = (640, 360)
STROKES = re.compile(b"\xff{1,12}(?=\x00)")


def density(mask: Image.Image) -> float:
    """Look for a line of several thin strokes of similar height, ignoring solid objects."""
    raw = mask.tobytes()
    run = pixels = peak = 0
    for offset in range(0, len(raw), SIZE[0]):
        row = raw[offset:offset + SIZE[0]]
        spans = STROKES.findall(row)
        count = sum(map(len, spans))
        if len(spans) >= 9 and count >= 23:
            run += 1
            pixels += count
            if run >= 5:
                peak = max(peak, pixels)
        else:
            run = pixels = 0
    return peak / (SIZE[0] * 120)


def on_art(path: Path) -> float:
    with Image.open(path) as image:
        still = image.convert("L").resize(SIZE)
    return density(still.point(lambda v: 255 if v > 225 else 0))


def added(clip: Path, still: Path) -> float:
    """Measure new light strokes across the whole picture, including short flashes."""
    with Image.open(still) as image:
        reference = image.convert("L").resize(SIZE)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-i", str(clip), "-an", "-vf",
           "fps=10,scale=640:360", "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    peak, count = 0., 0
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while raw := proc.stdout.read(SIZE[0] * SIZE[1]):
            now = Image.frombytes("L", SIZE, raw)
            brighter = ImageChops.subtract(now, reference).point(lambda v: 255 if v > 75 else 0)
            light = now.point(lambda v: 255 if v > 158 else 0)
            peak = max(peak, density(ImageChops.darker(light, brighter)))
            count += 1
    if proc.returncode or not count:
        raise RuntimeError("Couldn't check the clip for writing")
    return peak
