"""Compile operator-provided team productions. Untrusted writer plans retain their existing limit."""

import re


def validate(spec):
    cast = spec["cast"]
    names = {m["name"].casefold() for m in cast}
    ids = {m["id"] for m in cast}
    if (
        not 1 <= len(ids) == len(cast) <= 24
        or not spec["title"].strip()
        or len(spec["title"]) > 80
        or not 1 <= len(spec["world"]) <= 500
        or not 1 <= len(spec["audience"]) <= 100
        or len(names) != len(cast)
        or any(not 1 <= len(n.strip()) <= 40 for n in names)
        or spec["audio"] not in ("voice", "captions")
        or not 2 <= len(spec["shots"]) <= 24
    ):
        raise ValueError("Invalid ensemble")
    groups = {m["group"] for m in cast}
    if any(sum(m["group"] == group for m in cast) > 6 for group in groups):
        raise ValueError("Split groups larger than six")
    present = set()
    for shot in spec["shots"]:
        players = set(shot["players"])
        kind = shot["kind"]
        fields = {
            "kind",
            "scene",
            "see",
            "seconds",
            "players",
            "camera",
            "line",
            "speaker",
            "how",
            "text",
            "proof",
            "sound",
            "glasses",
        }
        if (
            set(shot) - fields
            or shot["seconds"] % 0.25
            or (kind == "talk" and not shot.get("line"))
            or any(len(shot.get(k, "")) > n for k, n in (("scene", 50), ("camera", 120), ("sound", 120)))
            or kind not in ("action", "talk", "screen", "portrait", "end")
            or len(players) != len(shot["players"])
            or not players <= ids
            or not 1.25 <= shot["seconds"] <= 8
            or not 1 <= len(shot["see"]) <= 600
            or len(shot.get("line", "")) > 300
            or len(shot.get("text", "")) > 60
        ):
            raise ValueError("Invalid scene")
        if kind == "portrait" and players != ids:
            raise ValueError("Portrait must include everyone")
        if kind != "portrait" and len(players) > 6 or kind in ("action", "talk") and not players:
            raise ValueError("Use one small cast per shot")
        if (kind == "screen") != bool(shot.get("proof")) or not re.fullmatch(
            r"[a-z0-9_-]+\.mp4", shot.get("proof", "ok.mp4")
        ):
            raise ValueError("Only staged demo footage is allowed")
        if bool(shot.get("speaker")) != bool(shot.get("line")) or shot.get("line") and shot["speaker"] not in players:
            raise ValueError("Unassigned line")
        present |= players
    if present != ids or sum(s["seconds"] for s in spec["shots"]) > 60:
        raise ValueError("Missing teammate or too long")


def portrait(spec, references, out, glasses=False):
    """A contact print. Each face is the left half of one signed-off character sheet."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps

    from . import edit

    frame = Image.new("RGB", (1920, 1080), "#101b1b")
    draw = ImageDraw.Draw(frame)
    font = ImageFont.truetype(str(edit.FONT), 24)
    cast = spec["cast"]
    size = min(285, 920 // ((len(cast) + 5) // 6))
    for index, member in enumerate(cast):
        row, col = divmod(index, 6)
        count = min(6, len(cast) - 6 * row)
        left = 960 + (2 * col - count) * size // 2
        top = 52 + row * size
        side = size - 12
        with Image.open(references[member["id"]]) as sheet:
            face = sheet.crop((0, 0, sheet.width // 2, sheet.height))
            tile = ImageOps.fit(face.convert("RGB"), (side, side), method=Image.Resampling.LANCZOS)
        frame.paste(tile, (left, top))
        if bool(glasses) != bool(member.get("wears_glasses")):
            x, y, w = member.get("eyes", [0.5, 0.45, 0.56])
            x, y, w = left + side * x, top + side * y, side * w
            draw.line([x - w * 0.52, y, x + w * 0.52, y], fill="black", width=7)
            for offset in (-0.5, 0.03):
                a = x + offset * w
                draw.rounded_rectangle(
                    [a, y - w * 0.05, a + w * 0.47, y + w * 0.20],
                    radius=w * 0.07,
                    fill="#091112",
                    outline="#476366",
                    width=2,
                )
                draw.line([a + 9, y + 3, a + w * 0.30, y + 3], fill="#8ca6a2", width=2)
        draw.rectangle((left, top + side - 36, left + side, top + side), fill="#172727")
        label = member["name"]
        scale = min(1, (side - 12) / max(1, font.getlength(label)))
        draw.text(
            (left + side // 2, top + side - 18),
            label,
            anchor="mm",
            fill="#f5f1e8",
            font=font.font_variant(size=int(24 * scale)),
        )
    frame.save(out)


def compile_plan(spec, rows, folder):
    """Normalize a trusted local production with the same checks as an illustrated Slack plan."""
    import json
    import shutil
    from types import SimpleNamespace

    from . import film

    validate(spec)
    inputs = folder / "inputs"
    art = folder / "people"
    for path in (inputs, art):
        path.mkdir(parents=True, exist_ok=True)
    team, cast, voices, refs = {}, [], {}, {}
    for index, m in enumerate(spec["cast"]):
        uid = m["id"]
        row = rows[uid]
        key = "actor" + chr(97 + index)
        team[key] = {"name": m["name"], "slack": uid, "looks": row["looks"]}
        if row["voice"]:
            voices[key] = row["voice"]
        refs[uid] = art / f"{key}-approved.png"
        shutil.copyfile(row["picture"], refs[uid])
        cast.append({"name": m["name"], "person": key})
    (art / "people.json").write_text(json.dumps(team))
    shots = []
    for index, shot in enumerate(spec["shots"]):
        item = dict(shot, scene=shot.get("scene") or f"Take {index + 1}", music="off")
        if speaker := shot.get("speaker"):
            item["who"] = rows[speaker]["name"]
        if shot["kind"] == "portrait":
            file = inputs / f"portrait-{index}.png"
            portrait(spec, refs, file, shot.get("glasses", False))
            item.update(kind="screen", file="inputs/" + file.name)
        elif shot["kind"] == "screen":
            item["file"] = "inputs/" + shot["proof"]
        shots.append(item)
    path = folder / "script.json"
    path.write_text(
        json.dumps(
            {
                "title": spec["title"],
                "audience": spec["audience"],
                "world": spec["world"],
                "audio": spec["audio"],
                "format": "skit",
                "script_mode": "exact",
                "cast": cast,
                "shots": shots,
            }
        )
    )
    plan = film.read(path, voices, folder, team, ensemble=True)
    if not plan or plan["needs"] or len(plan["shots"]) != len(shots):
        raise ValueError("Incomplete team film")
    plan["ensemble"] = True
    for raw, shot in zip(shots, plan["shots"]):
        if shot["line"] != raw.get("line", "") or shot["kind"] != raw["kind"] or shot["seconds"] != raw["seconds"]:
            raise ValueError("Review timing and dialogue before rendering")
        shot["players"] = [rows[u]["name"] for u in raw["players"]]
    return plan, SimpleNamespace(home=folder, folder=art), voices


def make(bot, job, spec, rows, folder, watch):
    import shutil
    from pathlib import Path

    from . import casting, filmkit

    inputs = folder / "inputs"
    inputs.mkdir(parents=True, exist_ok=True)
    for shot in spec["shots"]:
        if proof := shot.get("proof"):
            shutil.copyfile(Path(bot.home) / "team-footage" / proof, inputs / proof)
    plan, faces, voices = compile_plan(spec, rows, folder)
    if casting.permit(casting.readiness(bot.home, casting.project(bot.home))) != casting.permit(rows):
        raise ValueError("The production changed")
    return filmkit.make(plan, folder, folder, voices, 1, watch, faces)
