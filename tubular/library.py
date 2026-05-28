"""Library layout + Kodi music-video .nfo sidecar."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from .models import Candidate, Track
from .util import sanitize_filename


def target_path(out_dir: Path, track: Track) -> Path:
    """Where the .mp4 for this track should land."""
    name = sanitize_filename(f"{track.artist} - {track.title}")
    return out_dir / f"{name}.mp4"


def write_nfo(track: Track, candidate: Candidate, video_path: Path) -> Path:
    """Write a Kodi `.nfo` musicvideo sidecar next to the video file."""
    root = ET.Element("musicvideo")
    ET.SubElement(root, "title").text = track.title
    ET.SubElement(root, "artist").text = track.artist
    if candidate.url:
        ET.SubElement(root, "trailer").text = candidate.url
    if track.duration_s:
        ET.SubElement(root, "runtime").text = str(max(1, track.duration_s // 60))
    ET.SubElement(root, "studio").text = candidate.channel or candidate.provider
    if track.spotify_uri:
        u = ET.SubElement(root, "uniqueid", {"type": "spotify", "default": "true"})
        u.text = track.spotify_uri.split(":")[-1]
    nfo_path = video_path.with_suffix(".nfo")
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(nfo_path, encoding="utf-8", xml_declaration=True)
    return nfo_path
