"""YouTube provider — uses yt-dlp's built-in `ytsearch` to find candidates.

No YouTube Data API key required. We ask yt-dlp to do a flat search (fast,
no per-video network calls) and return basic metadata; the scoring module
inspects this metadata to rank candidates.
"""
from __future__ import annotations

import logging
from typing import Any

import yt_dlp

from ..models import Candidate, Track
from .base import Provider

log = logging.getLogger("tubular.youtube")


class YouTubeProvider(Provider):
    def search(self, track: Track, *, limit: int = 8) -> list[Candidate]:
        queries = self._queries(track)
        seen: dict[str, Candidate] = {}
        for q in queries:
            self._search_one(q, limit, seen)
            if len(seen) >= limit * 2:
                break
        return list(seen.values())

    @staticmethod
    def _queries(track: Track) -> list[str]:
        base = f"{track.artist} {track.title}"
        return [
            f"{base} official music video",
            f"{base} music video",
            f"{base} official video",
            base,
        ]

    def _search_one(self, query: str, limit: int, sink: dict[str, Candidate]) -> None:
        opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
            "skip_download": True,
            "noplaylist": True,
            "default_search": "ytsearch",
        }
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)
        except Exception as e:  # network errors, age-gated, etc.
            log.warning("YT search failed for %r: %s", query, e)
            return
        for entry in (info or {}).get("entries", []) or []:
            vid = entry.get("id")
            if not vid or vid in sink:
                continue
            sink[vid] = Candidate(
                provider="youtube",
                video_id=vid,
                url=entry.get("url") or f"https://www.youtube.com/watch?v={vid}",
                title=entry.get("title") or "",
                channel=entry.get("channel") or entry.get("uploader") or "",
                duration_s=entry.get("duration"),
                height=None,  # not present in flat search; resolved at download time
                view_count=entry.get("view_count"),
            )
