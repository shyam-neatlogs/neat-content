"""Stage the build context from an explicit file list, then pack it as a reproducible tar.gz.

python3 -IB context.py            -> prints the staged folder, the tar path and its sha256
Nothing secret is read: only the files listed here, the personal and team design skills and two
Neatlogs identity files. Tests, caches and agent configs are left out.
"""
import gzip
import hashlib
import json
import io
import shutil
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "build"
SKILLS = Path.home() / ".codex/skills"
PERSONAL = ["visual-evidence", "personal-design-taste", "neatlogs-house-style",
            "chrome-existing-session", "browser-capture", "neatlogs-qat-vm",
            "facet-kit", "workflow-lanes", "neatlogs-architecture"]
IDENTITY = Path("<path to the design identity folder>")
TEAM = {"neat-soft": Path("<path to the team skill>")}  # team plugin skills
FACET = HERE.parent / "build/facet"   # exported Facet main: out/facet (Linux binary) and src/skills/facet
# Our own code: every file in these folders (a new boot script or tool can never be left out).
FILES = ["Dockerfile", "requirements.txt", "skill/neat-content/SKILL.md"] + sorted(
    str(p.relative_to(HERE)) for d in ("neatcontent", "boot", "library")
    for p in (HERE / d).iterdir() if p.is_file() and p.suffix in (".py", ".sh", ".json"))
SKIP_DIRS = {"tests", "__pycache__", "agents"}
SKIP_NAMES = {".DS_Store"}


def stage() -> Path:
    root = OUT / "context"
    if root.exists():
        shutil.rmtree(root)
    for name in FILES:
        dest = root / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / name, dest)
    ident = root / "skill/neat-content/identity"
    ident.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(IDENTITY / "DESIGN.md", ident / "DESIGN.md")
    shutil.copyfile(IDENTITY / "tokens/kit.json", ident / "kit.json")
    binary = FACET / "out/facet"
    if not binary.is_file():
        raise SystemExit("missing build/facet/out/facet: run build/facet/build.sh first")
    (root / "vendor").mkdir()
    shutil.copyfile(binary, root / "vendor/facet")
    for skill, src in [(s, SKILLS / s) for s in PERSONAL] + list(TEAM.items()) + [("facet", FACET / "src/skills/facet")]:
        if not (src / "SKILL.md").is_file():
            raise SystemExit(f"missing skill {skill}")
        for path in sorted(src.rglob("*")):
            rel = path.relative_to(src)
            if path.is_dir() or SKIP_DIRS & set(rel.parts) or path.name in SKIP_NAMES or path.is_symlink():
                continue
            dest = root / "skills" / skill / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
    (root / "neatcontent" / "build_info.json").write_text(json.dumps(build_info(root), indent=1))
    return root


def build_info(root: Path) -> dict:
    """What this image holds, so every trace says which build ran it."""
    import re
    import time
    skills = {}
    for d in sorted((root / "skills").iterdir()):
        head = (d / "SKILL.md").read_text()[:600]
        version = re.search(r"^version:\s*(\S+)", head, re.M)
        change = d / "CHANGELOG.md"
        latest = re.findall(r"\b(\d+\.\d+\.\d+)\b", change.read_text()) if change.is_file() else []
        skills[d.name] = (version.group(1) if version else (max(latest, key=lambda v: tuple(map(int, v.split("."))))
                                                             if latest else "")) or digest_dir(d)[:10]
    return {"built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "bot_code": digest_dir(root / "neatcontent")[:12], "skill_text": digest_dir(root / "skill")[:12],
            "facet": hashlib.sha256((root / "vendor/facet").read_bytes()).hexdigest()[:12], "skills": skills}


def digest_dir(d: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(x for x in d.rglob("*") if x.is_file() and x.name != "build_info.json"):
        h.update(str(f.relative_to(d)).encode()); h.update(f.read_bytes())
    return h.hexdigest()


def pack(root: Path) -> Path:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for path in sorted(root.rglob("*")):
            info = tar.gettarinfo(str(path), arcname=str(path.relative_to(root)))
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mtime = 0
            info.mode = 0o755 if path.is_dir() or path.suffix == ".sh" or path.name == "facet" and path.is_file() and path.parent.name == "vendor" else 0o644
            if path.is_file():
                with open(path, "rb") as fh:
                    tar.addfile(info, fh)
            else:
                tar.addfile(info)
    target = OUT / "context.tar.gz"
    with open(target, "wb") as fh, gzip.GzipFile(fileobj=fh, mode="wb", mtime=0) as gz:
        gz.write(buf.getvalue())
    return target


if __name__ == "__main__":
    root = stage()
    tar = pack(root)
    digest = hashlib.sha256(tar.read_bytes()).hexdigest()
    count = sum(1 for p in root.rglob("*") if p.is_file())
    print(f"staged {count} files in {root}")
    print(f"{tar} {tar.stat().st_size} bytes sha256 {digest}")
    sys.exit(0)
