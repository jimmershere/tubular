from tubular.spotify import extract_playlist_id


def test_extract_from_url():
    url = "https://open.spotify.com/playlist/37i9dQZF1E4FikB2Qlhwwe?si=abc"
    assert extract_playlist_id(url) == "37i9dQZF1E4FikB2Qlhwwe"


def test_extract_from_uri():
    assert extract_playlist_id("spotify:playlist:37i9dQZF1E4FikB2Qlhwwe") == "37i9dQZF1E4FikB2Qlhwwe"


def test_extract_from_bare_id():
    assert extract_playlist_id("37i9dQZF1E4FikB2Qlhwwe") == "37i9dQZF1E4FikB2Qlhwwe"


def test_extract_rejects_garbage():
    import pytest
    with pytest.raises(ValueError):
        extract_playlist_id("not a playlist")
