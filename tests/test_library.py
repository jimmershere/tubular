import xml.etree.ElementTree as ET
from pathlib import Path

from tubular.library import target_path, write_nfo
from tubular.models import Candidate, Track


def test_target_path_sanitizes():
    t = Track(spotify_uri="x", artist="AC/DC", title="T.N.T: Live!")
    p = target_path(Path("/tmp/out"), t)
    assert p.parent == Path("/tmp/out")
    assert p.suffix == ".mp4"
    assert "/" not in p.stem
    # ":" must be replaced (Kodi/SMB don't love it)
    assert ":" not in p.name


def test_nfo_has_required_fields(tmp_path):
    t = Track(spotify_uri="spotify:track:abc123", artist="Hinder",
              title="Without You", duration_s=240)
    c = Candidate(provider="youtube", video_id="yt1",
                  url="https://www.youtube.com/watch?v=yt1",
                  title="Hinder - Without You (Official Video)",
                  channel="HinderVEVO", duration_s=240, height=1080,
                  view_count=10_000_000)
    video = tmp_path / "Hinder - Without You.mp4"
    video.write_bytes(b"")
    nfo = write_nfo(t, c, video)
    tree = ET.parse(nfo)
    root = tree.getroot()
    assert root.tag == "musicvideo"
    assert root.findtext("artist") == "Hinder"
    assert root.findtext("title") == "Without You"
    assert root.findtext("trailer", "").startswith("https://www.youtube.com/")
    uid = root.find("uniqueid")
    assert uid is not None and uid.get("type") == "spotify"
    assert uid.text == "abc123"
