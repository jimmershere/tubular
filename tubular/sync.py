"""Top-level orchestration: playlist → candidates → ranked pick → download."""
from __future__ import annotations

import logging
from pathlib import Path

from .config import Config
from .downloader import download, has_min_height, probe
from .library import target_path, write_nfo
from .manifest import Manifest
from .models import Candidate, DownloadResult, Track
from .providers import registry
from .scoring import rank
from .spotify import fetch_playlist

log = logging.getLogger("tubular.sync")


def _gather_candidates(track: Track, cfg: Config) -> list[Candidate]:
    candidates: list[Candidate] = []
    for name in cfg.providers:
        try:
            provider = registry.get(name)()
        except KeyError as e:
            log.warning("Unknown provider %r: %s", name, e)
            continue
        try:
            found = provider.search(track, limit=cfg.search_per_track)
        except Exception as e:
            log.warning("Provider %s search failed for %s: %s", name, track.display, e)
            found = []
        log.debug("provider %s returned %d candidates for %s", name, len(found), track.display)
        candidates.extend(found)
    return candidates


def _max_height(info: dict) -> int:
    return max((f.get("height") or 0) for f in (info.get("formats") or [{}])) or 0


def _pick_candidate(
    track: Track, candidates: list[Candidate], cfg: Config
) -> tuple[Candidate, int] | None:
    """Walk the ranked list and return (winner, height_to_request).

    Strategy:
      1. Probe up to top-6 ranked candidates.
      2. First candidate meeting `cfg.min_height` wins at min_height.
      3. Otherwise remember the highest-quality probed candidate and, if
         `allow_best_available`, return it at its best height.
    """
    ranked = rank(track, candidates, allow_fallback=cfg.fallback_to_lyric)
    best_fallback: tuple[Candidate, int] | None = None
    for cand in ranked[:6]:
        info = probe(cand, cfg)
        if not info:
            continue
        h_max = _max_height(info)
        cand.height = h_max
        if has_min_height(info, cfg.min_height):
            return cand, cfg.min_height
        if cfg.fallback_height and has_min_height(info, cfg.fallback_height):
            if best_fallback is None or h_max > best_fallback[1]:
                best_fallback = (cand, cfg.fallback_height)
            continue
        if cfg.allow_best_available and (best_fallback is None or h_max > best_fallback[1]):
            best_fallback = (cand, max(1, h_max))
    if cfg.strict_min_height:
        return None
    return best_fallback


def sync_track(track: Track, cfg: Config, manifest: Manifest) -> DownloadResult:
    if manifest.has_valid(track.spotify_uri):
        e = manifest.get(track.spotify_uri) or {}
        log.info("skip (already downloaded): %s", track.display)
        return DownloadResult(track=track, candidate=None, path=e.get("path"),
                              status="skipped", message="already in manifest")

    out_path = target_path(cfg.output_dir, track)
    if out_path.exists():
        manifest.record(
            track.spotify_uri,
            path=str(out_path), provider="local", video_id="",
            title=track.title, artist=track.artist, height=None,
        )
        log.info("skip (file already on disk): %s", out_path.name)
        return DownloadResult(track=track, candidate=None, path=str(out_path),
                              status="skipped", message="file already present")

    candidates = _gather_candidates(track, cfg)
    if not candidates:
        return DownloadResult(track=track, candidate=None, path=None,
                              status="no-candidate", message="no provider results")

    picked = _pick_candidate(track, candidates, cfg)
    if not picked:
        return DownloadResult(track=track, candidate=None, path=None,
                              status="no-candidate",
                              message=f"no candidate meets {cfg.min_height}p")
    pick, target_h = picked
    if target_h < cfg.min_height:
        log.warning("fallback height %dp (best available) for %s", pick.height or target_h, track.display)

    log.info("downloading %s ← %s (%s, score=%.2f, target>=%dp, best=%sp) %s",
             track.display, pick.url, pick.channel, pick.score, target_h,
             pick.height or "?", "; ".join(pick.reasons[:4]))
    try:
        final = download(track, pick, cfg, out_path, target_height=target_h)
    except Exception as e:
        return DownloadResult(track=track, candidate=pick, path=None,
                              status="failed", message=str(e))

    if cfg.write_nfo:
        try:
            write_nfo(track, pick, final)
        except Exception as e:
            log.warning("nfo write failed for %s: %s", track.display, e)

    manifest.record(
        track.spotify_uri,
        path=str(final), provider=pick.provider, video_id=pick.video_id,
        title=track.title, artist=track.artist, height=pick.height,
    )
    return DownloadResult(track=track, candidate=pick, path=str(final),
                          status="downloaded", message=pick.url)


def sync_playlist(playlist_ref: str, cfg: Config) -> list[DownloadResult]:
    name, tracks = fetch_playlist(playlist_ref)
    log.info("playlist: %s (%d tracks) → %s", name, len(tracks), cfg.output_dir)
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = Manifest(cfg.output_dir / cfg.manifest_name)

    results: list[DownloadResult] = []
    for i, track in enumerate(tracks, 1):
        log.info("[%d/%d] %s", i, len(tracks), track.display)
        r = sync_track(track, cfg, manifest)
        results.append(r)
        manifest.save()  # persist after every track so a crash loses at most one
    return results
