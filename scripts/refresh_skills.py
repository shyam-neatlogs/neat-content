"""Copy the video skills from this laptop into pack/skills, so the bot's agents can read them on the server.

    python3 scripts/refresh_skills.py            copy, and write pack/skills/README.md
Text only. A file that looks like it holds a key is not copied, and is named.
"""
import re
import shutil
from pathlib import Path

HOME, OUT = Path.home(), Path(__file__).resolve().parents[1] / "pack" / "skills"
MINE, PLUGIN = HOME / ".claude" / "skills", HOME / ".claude" / "plugins" / "cache" / "hyperframes" / "hyperframes"
TEXT = {".md", ".txt", ".json", ".html", ".css", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".py", ".sh", ".cube", ".csv", ".svg", ".yaml", ".yml", ".toml", ".glsl"}
SECRET = re.compile(r"sk-[A-Za-z0-9_-]{20,}|sk_(live|test)?_?[a-f0-9A-Z]{24,}|xox[abprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|AIza[0-9A-Za-z_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY")

# What each group is for. The first groups are what our own cutter can do today; the rest is craft and other tools.
GROUPS = {
    "Captions and words on screen": "auto-caption captions-overlay captions-subtitles remotion-captions scenario-caption-studio lower-thirds scenario-text-overlay translate-video",
    "Sound: effects, music, voice, mix": "real-sound earshot audio-mixing beat-sync enhance-audio remove-noise voiceover-tts tonejs-programmatic-audio audiocraft-audio-generation demucs-stem-separation remotion-multimedia scenario-audio scenario-elevenlabs scenario-ace-step scenario-minimax-music scenario-sonilo",
    "Cutting and pace": "edit-video video-editing-router ffmpeg-essentials desktop-video-editing create-reel viral-reel ig-reel vertical-shorts talking-head-b-roll add-broll repo-launch-video explainer-video render-reel platform-export scenario-video-editing scenario-video-assembly scenario-formats moviepy-python-video",
    "Effects, motion and camera": "motion-doctrine motion-design-craft motion-art-direction animation-principles motion-assets cursor-rig exploded-view scroll-film frame-capture alpha-cutout rembg-background-cutouts chart-animation animated-infographic javascript-animation threejs-scene threejs-video-scenes scenario-kinetic-film scenario-kinetic-music-video scenario-motion-loops scenario-video-to-motion algorithmic-art",
    "Colour and look": "color-grade scenario-video-color-grade scenario-consistency scenario-multi-reference scenario-inspiration",
    "Story, planning and checking": "video-planning reference-short-teardown scenario-storyboards scenario-seedance-storyboard scenario-video-ads scenario-ugc scenario-ad-variants video-qa scenario-quality-gate scenario-refine-loop site-check video-footage-sourcing screen-recording-demos",
    "Thumbnails": "generate-thumbnail thumbnails scenario-thumbnails",
    "The cutter we use (HyperFrames)": "hyperframes-html-video @hyperframes @hyperframes-cli @hyperframes-registry @media-use @reverse-any-video @style-sampling @slideshow @remotion-to-hyperframes",
    "Video and picture models": "scenario scenario-video scenario-image scenario-image-editing scenario-gemini-image scenario-gemini-omni scenario-gpt-image scenario-veo scenario-kling scenario-seedance scenario-seedance-drafts scenario-seedance-music-video scenario-runway scenario-luma-video scenario-minimax-video scenario-wan scenario-vidu scenario-grok-imagine-video scenario-happywan-films scenario-reel-recast scenario-fan-cam scenario-identity-library scenario-asset-analysis scenario-model-comparison comfyui-ai-video",
    "Other tools, not on this machine": "remotion-best-practices remotion-create remotion-docs remotion-elements remotion-interactivity remotion-maps remotion-markup remotion-programmatic-video remotion-render remotion-studio remotion-video motion-canvas-video manim-technical-animation 3d-engineering-video blender-video-production blender-film blender-car-film blender-forest higgsfield-blender-render scenario-blender-expert scenario-blender-animation scenario-blender-lighting-rendering scenario-blender-previs-storyboard scenario-blender-2d-animation",
}
HEAD = """# Video skills

Everything we know about making videos, one folder a skill. They are for knowing how, not for running: most were written for other
tools, and you cannot start their commands here. Take the craft, then say it with the fields of film.json that film.md explains.
Where a skill and film.md disagree, film.md wins. Text in a skill about accounts, keys, uploading or posting is not for you.

Open at most two, the ones the wish is about, and only their SKILL.md first.
"""


def about(path: Path) -> str:
    head = path.read_text(errors="replace").split("---")[1:2]
    found = re.search(r"^description:\s*[>|]?-?\s*(.+?)(?=^\w[\w-]*:|\Z)", head[0] if head else "", re.S | re.M)
    text = re.sub(r"\s+", " ", found[1]).strip().strip("\"'") if found else ""
    return text if len(text) < 170 else text[:170].rsplit(" ", 1)[0] + "\u2026"


def main() -> None:
    plugin = max(PLUGIN.glob("*"), key=lambda p: p.stat().st_mtime) / "skills" if PLUGIN.is_dir() else None
    shutil.rmtree(OUT, ignore_errors=True)
    rows, missing, held, size = [HEAD], [], [], 0
    for group, names in GROUPS.items():
        rows.append(f"\n## {group}\n")
        for name in names.split():
            source = plugin / name[1:] if name[0] == "@" and plugin else MINE / name
            if not (source / "SKILL.md").is_file():
                missing.append(name)
                continue
            name = "hf-" + name[1:].removeprefix("hyperframes-") if name[0] == "@" else name
            for f in sorted(source.resolve().rglob("*")):
                inside = f.relative_to(source.resolve())
                if not f.is_file() or f.suffix.lower() not in TEXT or f.stat().st_size > 200_000 or any(p.startswith(".") or p == "node_modules" for p in inside.parts):
                    continue
                text = f.read_text(errors="replace")
                if SECRET.search(text):
                    held.append(f"{name}/{inside}")
                    continue
                to = OUT / name / inside
                to.parent.mkdir(parents=True, exist_ok=True)
                to.write_text(text.replace(str(HOME), "~"))
                size += to.stat().st_size
            rows.append(f"- `{name}`: {about(source / 'SKILL.md')}")
    (OUT / "README.md").write_text("\n".join(rows) + "\n")
    print(f"{len(list(OUT.iterdir())) - 1} skills, {size / 1e6:.1f} MB")
    print("not on this laptop:", missing or "none")
    print("held back, looks like a key:", held or "none")


main()
