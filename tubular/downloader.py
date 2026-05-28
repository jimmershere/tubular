"""yt-dlp wrapper: download a Candidate at 1080p+ as a single muxed mp4."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yt_dlp

from .config import Config
from .models import Candidate, Track

log = logging.getLogger("tubular.dl")


def _format_selector(cfg: Config, *, target_height: int | None = None) -> str:
    """Build a yt-dlp format selector. `target_height` overrides cfg.min_height when set.

    The selector cascades: preferred mp4-muxable streams first, falling back to
    any merge, then to single-file `best` at the same height threshold, then —
    unless `strict_min_height` is set — `best` at any height.
    """
    h = target_height if target_height is not None else cfg.min_height
    parts = [
        f"bv*[height>={h}][ext=mp4]+ba[ext=m4a]",
        f"bv*[height>={h}]+ba",
        f"bv*[height>={h}]",
        f"b[height>={h}][ext=mp4]",
        f"b[height>={h}]",
    ]
    if cfg.fallback_height and cfg.fallback_height < h:
        fh = cfg.fallback_height
        parts += [
            f"bv*[height>={fh}][ext=mp4]+ba[ext=m4a]",
            f"bv*[height>={fh}]+ba",
            f"b[height>={fh}]",
        ]
    if not cfg.strict_min_height:
        parts += ["bv*+ba/best"]
    return "/".join(parts)


def probe(candidate: Candidate, cfg: Config) -> dict[str, Any] | None:
    """Fetch full format metadata for a candidate without downloading."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
    }
    if cfg.cookies_from_browser:
        opts["cookiesfrombrowser"] = (cfg.cookies_from_browser,)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(candidate.url, download=False)
    except Exception as e:
        log.warning("probe %s failed: %s", candidate.url, e)
        return None


def has_min_height(info: dict[str, Any], min_height: int) -> bool:
    fmts = info.get("formats") or []
    for f in fmts:
        h = f.get("height") or 0
        if f.get("vcodec") not in (None, "none") and h >= min_height:
            return True
    return False


def download(
    track: Track,
    candidate: Candidate,
    cfg: Config,
    out_path: Path,
    *,
    target_height: int | None = None,
) -> Path:
    """Download `candidate` to exactly `out_path` (a .mp4 path).

    If `target_height` is given, the format selector starts there instead of
    cfg.min_height — used when we've already accepted a sub-1080p fallback.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fmt = _format_selector(cfg, target_height=target_height)
    opts: dict[str, Any] = {
        "format": fmt,
        "merge_output_format": "mp4",
        "outtmpl": str(out_path.with_suffix("")) + ".%(ext)s",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "retries": 5,
        "fragment_retries": 5,
        "concurrent_fragment_downloads": 4,
        "restrictfilenames": False,
        "windowsfilenames": False,
        "postprocessors": [
            {"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"},
        ],
    }
    if cfg.cookies_from_browser:
        opts["cookiesfrombrowser"] = (cfg.cookies_from_browser,)
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([candidate.url])

    # yt-dlp may produce .mp4 or .mkv depending on stream codecs;
    # the remuxer above will normalize to .mp4 in most cases.
    final = out_path.with_suffix(".mp4")
    if final.exists():
        return final
    # Fallback: pick whatever single file matches the stem.
    stem = out_path.with_suffix("").name
    for sibling in out_path.parent.iterdir():
        if sibling.is_file() and sibling.stem == stem and sibling.suffix in {".mp4", ".mkv", ".webm"}:
            return sibling
    raise FileNotFoundError(f"yt-dlp produced no file for {candidate.url}")
