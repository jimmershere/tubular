from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_OUTPUT = Path.home() / "floor2-media" / "music-videos"


@dataclass
class Config:
    output_dir: Path = DEFAULT_OUTPUT
    min_height: int = 1080                   # preferred minimum height
    fallback_height: int | None = 720        # second tier if no 1080p exists
    allow_best_available: bool = True        # last resort: take the highest-res of any candidate
    strict_min_height: bool = False          # if True, refuse anything below min_height
    fallback_to_lyric: bool = True           # "fanedit lover" — accept lyric / fan videos
    providers: list[str] = field(default_factory=lambda: ["youtube"])
    search_per_track: int = 8                # how many candidates to consider
    yt_dlp_extra_args: list[str] = field(default_factory=list)
    cookies_from_browser: str | None = None  # e.g. "firefox" — passed to yt-dlp
    manifest_name: str = ".tubular-manifest.json"
    write_nfo: bool = True                   # Kodi music-video sidecar

    @classmethod
    def load(cls, path: Path | None = None) -> "Config":
        cfg = cls()
        candidates: list[Path] = []
        if path:
            candidates.append(path)
        candidates += [
            Path.cwd() / "tubular.toml",
            Path.home() / ".config" / "tubular" / "config.toml",
        ]
        for p in candidates:
            if p and p.exists():
                with p.open("rb") as f:
                    raw = tomllib.load(f)
                for k, v in raw.items():
                    if hasattr(cfg, k):
                        if k == "output_dir":
                            v = Path(os.path.expanduser(v))
                        setattr(cfg, k, v)
                break
        return cfg
