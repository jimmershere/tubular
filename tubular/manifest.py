"""Persistent record of which Spotify tracks have been mapped to which video files.

Keeps `tubular sync` idempotent: re-running won't re-download tracks already
present, and lets the user audit/undo individual mappings.
"""
from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any


class Manifest:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._data: dict[str, Any] = {"version": 1, "entries": {}}
        if path.exists():
            try:
                self._data = json.loads(path.read_text())
                self._data.setdefault("entries", {})
            except json.JSONDecodeError:
                pass

    def get(self, spotify_uri: str) -> dict[str, Any] | None:
        return self._data["entries"].get(spotify_uri)

    def has_valid(self, spotify_uri: str) -> bool:
        e = self.get(spotify_uri)
        if not e:
            return False
        p = e.get("path")
        return bool(p and Path(p).exists())

    def record(
        self,
        spotify_uri: str,
        *,
        path: str,
        provider: str,
        video_id: str,
        title: str,
        artist: str,
        height: int | None,
    ) -> None:
        self._data["entries"][spotify_uri] = {
            "path": path,
            "provider": provider,
            "video_id": video_id,
            "title": title,
            "artist": artist,
            "height": height,
            "downloaded_at": int(time.time()),
        }

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Atomic write so an interrupted run can't corrupt the manifest.
        with tempfile.NamedTemporaryFile(
            "w", delete=False, dir=str(self.path.parent), prefix=".manifest-", suffix=".tmp"
        ) as f:
            json.dump(self._data, f, indent=2, sort_keys=True)
            tmp = f.name
        os.replace(tmp, self.path)
