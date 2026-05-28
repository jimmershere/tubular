from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Track:
    """A song to be matched to a music video."""
    spotify_uri: str
    artist: str
    title: str
    duration_s: Optional[int] = None
    isrc: Optional[str] = None

    @property
    def display(self) -> str:
        return f"{self.artist} — {self.title}"


@dataclass
class Candidate:
    """A music-video candidate from a provider."""
    provider: str
    video_id: str
    url: str
    title: str
    channel: str
    duration_s: Optional[int]
    height: Optional[int]
    view_count: Optional[int]
    score: float = 0.0
    reasons: list[str] = field(default_factory=list)


@dataclass
class DownloadResult:
    track: Track
    candidate: Optional[Candidate]
    path: Optional[str]
    status: str  # "downloaded" | "skipped" | "failed" | "no-candidate"
    message: str = ""
