"""Resolve a public Spotify playlist URL/URI/ID to a list of Tracks.

Uses the embeddable /embed/playlist/<id> page, which server-side-renders the
track list as JSON in a __NEXT_DATA__ block. No API credentials required, and
this works for both user-curated and Spotify-curated (algorithmic) playlists.
"""
from __future__ import annotations

import json
import re
import urllib.request
from urllib.parse import urlparse

from .models import Track

_NEXT_RE = re.compile(
    r'<script id="__NEXT_DATA__"[^>]*>(.+?)</script>', re.S
)
_PLAYLIST_ID_RE = re.compile(r"([0-9A-Za-z]{22})")
_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def extract_playlist_id(ref: str) -> str:
    """Accept a Spotify playlist URL, URI, or bare ID and return the ID."""
    ref = ref.strip()
    if ref.startswith("spotify:playlist:"):
        return ref.split(":")[-1]
    if "://" in ref:
        parsed = urlparse(ref)
        parts = [p for p in parsed.path.split("/") if p]
        if "playlist" in parts:
            i = parts.index("playlist")
            if i + 1 < len(parts):
                return parts[i + 1]
    m = _PLAYLIST_ID_RE.fullmatch(ref)
    if m:
        return m.group(1)
    raise ValueError(f"Could not extract a Spotify playlist id from: {ref!r}")


def fetch_playlist(ref: str, *, timeout: int = 20) -> tuple[str, list[Track]]:
    """Return (playlist_name, tracks)."""
    pid = extract_playlist_id(ref)
    url = f"https://open.spotify.com/embed/playlist/{pid}"
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8", errors="replace")
    m = _NEXT_RE.search(body)
    if not m:
        raise RuntimeError("Spotify embed page did not contain __NEXT_DATA__")
    data = json.loads(m.group(1))
    entity = data["props"]["pageProps"]["state"]["data"]["entity"]
    name = entity.get("name") or pid
    tracks: list[Track] = []
    for item in entity.get("trackList", []):
        # subtitle is "Artist" (multiple artists joined by ", "); title is song name
        artist = (item.get("subtitle") or "").strip()
        title = (item.get("title") or "").strip()
        uri = item.get("uri") or ""
        dur_ms = item.get("duration") or 0
        if not artist or not title:
            continue
        tracks.append(
            Track(
                spotify_uri=uri,
                artist=artist,
                title=title,
                duration_s=int(dur_ms / 1000) if dur_ms else None,
            )
        )
    return name, tracks
