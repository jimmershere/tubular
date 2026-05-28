from tubular.models import Candidate, Track
from tubular.scoring import rank


def _cand(**kw):
    base = dict(provider="youtube", video_id="x", url="https://yt/x",
                title="", channel="", duration_s=None, height=None, view_count=None)
    base.update(kw)
    return Candidate(**base)


def test_official_channel_wins_over_reaction():
    track = Track(spotify_uri="spotify:track:1", artist="Hinder",
                  title="Lips of an Angel", duration_s=263)
    official = _cand(title="Hinder - Lips Of An Angel (Official Music Video)",
                     channel="HinderVEVO", duration_s=270, view_count=200_000_000)
    reaction = _cand(title="FIRST TIME REACTION to Hinder - Lips Of An Angel!!",
                     channel="Some Reactor", duration_s=900, view_count=1500)
    ranked = rank(track, [reaction, official])
    assert ranked[0] is official
    assert ranked[0].score > ranked[1].score


def test_karaoke_penalized():
    track = Track(spotify_uri="x", artist="Stone Sour", title="Through Glass", duration_s=270)
    karaoke = _cand(title="Stone Sour - Through Glass (Karaoke Instrumental)",
                    channel="KaraokeKing", duration_s=270)
    legit = _cand(title="Stone Sour - Through Glass [OFFICIAL VIDEO]",
                  channel="Stone Sour", duration_s=270, view_count=50_000_000)
    ranked = rank(track, [karaoke, legit])
    assert ranked[0] is legit


def test_wrong_song_same_artist_rejected():
    """Right artist, wrong song should NOT outscore the actually-correct song
    even when the wrong song has a huge view-count advantage."""
    track = Track(spotify_uri="x", artist="Hinder", title="Without You", duration_s=232)
    correct = _cand(title="Hinder - Without You", channel="Hinder",
                    duration_s=235, view_count=200_000)
    wrong_song = _cand(title="Hinder - Lips Of An Angel (Official Music Video)",
                       channel="Hinder", duration_s=263, view_count=200_000_000)
    ranked = rank(track, [wrong_song, correct])
    assert ranked[0] is correct, f"got: {[c.title for c in ranked]}"


def test_duration_outlier_demoted():
    track = Track(spotify_uri="x", artist="Halestorm", title="I Get Off", duration_s=210)
    one_hour = _cand(title="Halestorm - I Get Off [1 hour loop]",
                     channel="LoopMaster", duration_s=3600, view_count=10_000)
    normal = _cand(title="Halestorm - I Get Off (Official Video)",
                   channel="Halestorm", duration_s=215, view_count=5_000_000)
    ranked = rank(track, [one_hour, normal])
    assert ranked[0] is normal
