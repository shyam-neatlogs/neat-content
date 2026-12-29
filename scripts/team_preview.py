"""Render an offline cue reel. Uses cast marks, never Slack, stored likenesses or voices."""

import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

from neatcontent import edit, ensemble, filmkit, live


def font(size):
    return ImageFont.truetype(str(edit.FONT), size)


def mark(draw, x, y, scale, color):
    w = int(100 * scale)
    draw.rounded_rectangle((x - w, y - w, x + w, y + 30 * scale), radius=int(w * 0.24), fill=color)
    draw.rounded_rectangle((x - w, y + 40 * scale, x + w, y + 65 * scale), radius=int(w * 0.07), fill=color)
    for offset in (-0.82, 0.82):
        draw.line((x + w * offset, y + 65 * scale, x + w * offset, y + w), fill=color, width=max(2, int(w * 0.09)))


def slate(plan, shot, folder, refs, kept):
    picture = Image.new("RGB", (1920, 1080), "#0c191b")
    draw = ImageDraw.Draw(picture)
    accent, white = "#ffac5b", "#fff5df"
    if not shot.get("text"):
        draw.text(
            (124, 104),
            f"PRIVATE   /   TIMING TEST      •      {shot['n']:02}    {shot['scene'].upper()}",
            font=font(33),
            fill=accent,
        )
    line = shot["see"]
    rows, size = edit.fit(line, 1650, 76, 40, 3)
    if shot.get("text"):
        draw.multiline_text((120, 325), "\n".join(rows), font=font(min(50, size)), fill=white)
    else:
        draw.multiline_text((120, 195), "\n".join(rows), font=font(size), fill=white, spacing=8)
    count = len(shot["players"])
    dx = min(455, 1680 // count)
    for i, name in enumerate(shot["players"]):
        x = 960 + int(dx * (i - (count - 1) / 2))
        mark(draw, x, 610, 0.86, accent if name == shot["who"] else "#7bbeb4")
        draw.text((x, 759), name, font=font(36), anchor="mm", fill=white)
    path = folder / f"cue-{shot['n']}.png"
    picture.save(path)
    return path


def preview(project, output):
    spec = json.loads((project / "team-film.json").read_text())
    spec["audio"] = "captions"
    output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "inputs").mkdir()
        rows = {}
        for i, m in enumerate(spec["cast"]):
            path = folder / f"seat-{i}.png"
            im = Image.new("RGB", (800, 400), "#244346")
            draw = ImageDraw.Draw(im)
            mark(draw, 200, 180, 1.22, "#ffad61" if m.get("wears_glasses") else "#90cabe")
            draw.text((200, 48), f"{i + 1:02}", font=font(42), fill="#ffffff", anchor="mm")
            im.save(path)
            rows[m["id"]] = {"picture": path, "looks": "Seat mark", "voice": None, "name": m["name"]}
        for s in spec["shots"]:
            s["sound"] = ""
            if s.get("proof"):
                shutil.copyfile(project / "team-footage" / s["proof"], folder / "inputs" / s["proof"])
        plan, faces, voices = ensemble.compile_plan(spec, rows, folder)
        print(len(plan["cast"]), "roles", len(plan["shots"]), "shots", plan["seconds"], "seconds", flush=True)
        with (
            patch.object(filmkit, "picture", side_effect=slate),
            patch.object(filmkit, "moving", return_value=None),
            patch.object(filmkit, "sound", return_value=None),
            patch.object(filmkit, "suspect", return_value=None),
            patch.object(filmkit, "call", side_effect=AssertionError("Offline only")) as provider,
        ):
            result = filmkit.make(plan, folder, folder, voices, 1, live.Watch(), faces)
            provider.assert_not_called()
        if edit.frames(result["film"]) != round(plan["seconds"] * edit.FPS):
            raise ValueError("Unexpected frame count")
        shutil.copyfile(result["film"], output / "timing.mp4")
        print("Checks:", result["wrong"], flush=True)


if __name__ == "__main__":
    preview(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
