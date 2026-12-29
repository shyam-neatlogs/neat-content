"""What a film already has. A finished part is kept by what it shows, never by how we ask a model for it.

So a new prompt, or a new version of this bot, never remakes a finished shot. Only two things do: the shot itself
changed, or somebody asked for that part again (a `redo` in the plan), which gives it the next take.
"""
from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path


def key(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:16]


class Kept:
    def __init__(self, folder: Path):
        self.folder, self.path, self.lock = Path(folder), Path(folder) / "kept.json", threading.RLock()
        try:
            self.data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            self.data = {}
        for name in ("parts", "takes", "asked"):
            self.data.setdefault(name, {})

    def save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        part = self.path.with_suffix(".part")
        part.write_text(json.dumps(self.data, indent=1))
        part.replace(self.path)

    def take(self, kind: str, of: str) -> int:
        with self.lock:
            return self.data["takes"].get(f"{kind}:{of}", 0)

    def again(self, kind: str, of: str, mark: str) -> None:
        """Somebody wants this part once more. The mark says who asked, so a restart does not ask twice."""
        with self.lock:
            if mark not in self.data["asked"]:
                self.data["asked"][mark] = f"{kind}:{of}"
                self.data["takes"][f"{kind}:{of}"] = self.take(kind, of) + 1
                self.save()

    def get(self, kind: str, of: str) -> Path | None:
        with self.lock:
            name, take = self.data["parts"].get(f"{kind}:{of}", ("", -1))
        path = self.folder / name
        return path if name and take == self.take(kind, of) and path.is_file() else None

    def put(self, kind: str, of: str, path: Path) -> Path:
        with self.lock:
            self.data["parts"][f"{kind}:{of}"] = (str(Path(path).relative_to(self.folder)), self.take(kind, of))
            self.save()
        return path
