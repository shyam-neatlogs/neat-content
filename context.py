"""Stage what the image is built from, then pack it as a tar.gz that is the same for the same files.

python3 -IB context.py            -> prints the staged folder, the tar path and its sha256

Only files git tracks, and only from the folders listed here, are staged: a token file, the data
folder or anything else lying in the repo folder can never reach the image.
"""
import gzip
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "build"
TOP = ("Dockerfile", "requirements.txt")
FOLDERS = ("clients", "neatcontent", "library", "bin", "pack", "skill", "scripts", "tests", "boot", "camera")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, text=True, check=True).stdout


def files() -> list[str]:
    tracked = git("ls-files", "-z").split("\0")
    return sorted(n for n in tracked if n in TOP or n.split("/", 1)[0] in FOLDERS and "/" in n)


def stage(out: Path = OUT) -> Path:
    root = Path(out) / "context"
    if root.exists():
        shutil.rmtree(root)
    for name in files():
        dest = root / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / name, dest)
        dest.chmod(0o755 if runnable(dest, root) else 0o644)
    (root / "neatcontent" / "build_info.json").write_text(json.dumps(build_info(root), indent=1))
    return root


def build_info(root: Path) -> dict:
    """What this image holds, so a trace or a log can say which build ran."""
    commit = git("rev-parse", "--short=12", "HEAD").strip()
    changed = bool(git("status", "--porcelain", "--", *TOP, *FOLDERS).strip())
    return {"built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "commit": commit + ("+changes" if changed else ""),
            "bot_code": digest_dir(root / "neatcontent")[:12], "skill_text": digest_dir(root / "skill")[:12]}


def digest_dir(d: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(x for x in d.rglob("*") if x.is_file() and x.name != "build_info.json"):
        h.update(str(f.relative_to(d)).encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def runnable(path: Path, root: Path) -> bool:
    return path.is_dir() or path.suffix == ".sh" or path.relative_to(root).parts[0] == "bin"


def pack(root: Path, out: Path = OUT) -> Path:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for path in sorted(root.rglob("*")):
            info = tar.gettarinfo(str(path), arcname=str(path.relative_to(root)))
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mtime = 0
            info.mode = 0o755 if runnable(path, root) else 0o644
            if path.is_file():
                with open(path, "rb") as fh:
                    tar.addfile(info, fh)
            else:
                tar.addfile(info)
    target = Path(out) / "context.tar.gz"
    with open(target, "wb") as fh, gzip.GzipFile(fileobj=fh, mode="wb", mtime=0) as gz:
        gz.write(buf.getvalue())
    return target


if __name__ == "__main__":
    staged = stage()
    tar = pack(staged)
    digest = hashlib.sha256(tar.read_bytes()).hexdigest()
    count = sum(1 for p in staged.rglob("*") if p.is_file())
    print(f"staged {count} files in {staged}")
    print(f"{tar} {tar.stat().st_size} bytes sha256 {digest}")
    sys.exit(0)
