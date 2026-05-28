"""Rank Candidates for a Track.

Heuristics:
  + title contains both artist and song
  + channel matches artist or is *VEVO / artist - Topic / Official
  + duration close to Spotify duration (when both known)
  + has "music video" / "official" markers
  - title looks like a cover / reaction / remix when not asked for
  - duration is wildly off (e.g. nightcore-sped or "1 hour loop")
  + high view count (mild bonus, logarithmic)
"""
from __future__ import annotations

import math
import re

from .models import Candidate, Track
from .util import jaccard, normalize, token_set

# Common "song-title noise" tokens we should ignore when checking title overlap.
_TITLE_STOPWORDS = {
    "the", "a", "an", "of", "in", "on", "to", "and", "or", "for", "feat",
    "ft", "featuring", "remix", "version", "edit", "remastered", "remaster",
    "official", "music", "video", "audio", "live", "explicit", "clean",
}

_BAD_TOKENS = {
    "reaction", "react", "reacts", "reacting",
    "karaoke", "instrumental", "tutorial", "lesson",
    "cover", "covered", "covers",
    "8d", "nightcore", "sped",
    "interview", "podcast",
}
_GOOD_TOKENS = {"official", "music", "video", "vevo", "hd", "mv"}
_LYRIC_TOKENS = {"lyric", "lyrics", "lyricvideo"}
_FANEDIT_TOKENS = {"fanedit", "fan", "edit", "amv"}


def _channel_bonus(track: Track, channel: str) -> tuple[float, list[str]]:
    chan_n = normalize(channel)
    artist_n = normalize(track.artist)
    artist_tokens = set(artist_n.split())
    chan_tokens = set(chan_n.split())
    reasons: list[str] = []
    bonus = 0.0
    if "vevo" in chan_n and artist_tokens and artist_tokens.issubset(chan_tokens | {"vevo"}):
        bonus += 4.0
        reasons.append("VEVO channel")
    elif chan_n.endswith(" topic") and artist_tokens.issubset(chan_tokens):
        bonus += 1.5  # "- Topic" channels are audio-only but very canonical
        reasons.append("artist topic channel")
    elif artist_tokens and artist_tokens.issubset(chan_tokens):
        bonus += 3.0
        reasons.append("official-looking artist channel")
    elif artist_tokens and (artist_tokens & chan_tokens):
        bonus += 1.0
        reasons.append("partial channel match")
    return bonus, reasons


def _duration_bonus(track: Track, cand: Candidate) -> tuple[float, list[str]]:
    if not track.duration_s or not cand.duration_s:
        return 0.0, []
    diff = abs(track.duration_s - cand.duration_s)
    pct = diff / track.duration_s
    if pct <= 0.10:
        return 3.0, ["duration ±10%"]
    if pct <= 0.20:
        return 1.5, ["duration ±20%"]
    if pct >= 1.0:
        return -4.0, ["duration wildly off"]
    if pct >= 0.5:
        return -2.0, ["duration off >50%"]
    return 0.0, []


def score_candidate(track: Track, cand: Candidate, *, allow_fallback: bool = True) -> Candidate:
    reasons: list[str] = []
    score = 0.0

    artist_tokens = token_set(track.artist)
    title_tokens = token_set(track.title)
    cand_tokens = token_set(cand.title)

    artist_hit = bool(artist_tokens and artist_tokens.issubset(cand_tokens))
    title_hit = jaccard(title_tokens, cand_tokens)

    if artist_hit:
        score += 3.0
        reasons.append("artist in title")
    elif artist_tokens & cand_tokens:
        score += 1.0
        reasons.append("artist partial in title")
    else:
        score -= 1.5
        reasons.append("artist missing from title")

    # Title-content match: ALL non-stopword song-title tokens must appear in the
    # candidate title, otherwise it's almost certainly a different song.
    significant_title = {t for t in title_tokens if t not in _TITLE_STOPWORDS}
    if significant_title:
        present = significant_title & cand_tokens
        coverage = len(present) / len(significant_title)
        if coverage == 1.0:
            score += 5.0
            reasons.append("full song-title match")
        elif coverage >= 0.5:
            score += 2.0 * coverage
            reasons.append(f"partial song-title match {coverage:.0%}")
        else:
            # Very likely a different song — heavy penalty.
            score -= 6.0
            reasons.append(f"song-title mismatch {coverage:.0%}")

    score += 2.0 * title_hit  # mild Jaccard bonus on top
    reasons.append(f"title overlap {title_hit:.0%}")

    bonus, why = _channel_bonus(track, cand.channel)
    score += bonus
    reasons.extend(why)

    bonus, why = _duration_bonus(track, cand)
    score += bonus
    reasons.extend(why)

    title_norm_tokens = set(re.split(r"\W+", cand.title.lower()))
    if title_norm_tokens & _BAD_TOKENS:
        if "instrumental" in title_norm_tokens or "karaoke" in title_norm_tokens:
            score -= 3.0
            reasons.append("instrumental/karaoke")
        else:
            score -= 1.5
            reasons.append("undesired keyword")
    if title_norm_tokens & _GOOD_TOKENS:
        score += 1.0
        reasons.append("'official/music/video' keyword")
    if title_norm_tokens & _LYRIC_TOKENS:
        score += 0.5 if allow_fallback else -1.0
        reasons.append("lyric video")
    if title_norm_tokens & _FANEDIT_TOKENS:
        score += 0.75 if allow_fallback else -0.5
        reasons.append("fan edit")

    if cand.view_count and cand.view_count > 0:
        score += math.log10(cand.view_count) * 0.4
        reasons.append(f"views log10={math.log10(cand.view_count):.1f}")

    cand.score = score
    cand.reasons = reasons
    return cand


def rank(track: Track, candidates: list[Candidate], *, allow_fallback: bool = True) -> list[Candidate]:
    scored = [score_candidate(track, c, allow_fallback=allow_fallback) for c in candidates]
    scored.sort(key=lambda c: c.score, reverse=True)
    return scored
