# tubular

Sync a Spotify playlist to a Kodi-ready library of 1080p+ music videos / fanedits, sourced from YouTube and other public video sites.

```
spotify playlist → tubular → /your/library/Artist - Title.mp4
                                        + Artist - Title.nfo  (Kodi sidecar)
```

## Features

- **No Spotify credentials needed** for public playlists — uses the embed page's SSR'd track list.
- **No YouTube API key** — uses `yt-dlp`'s built-in search.
- **1080p+ by default**, configurable. Strict by default; opt-in fallback to 720p when no HD video exists.
- **Smart ranking** of candidates (VEVO/official channel, title match, duration match, view count, anti-cover/karaoke filters).
- **Idempotent**: a JSON manifest tracks what's been downloaded, so reruns only fetch missing tracks.
- **Kodi-ready**: writes `<musicvideo>` `.nfo` sidecars and `Artist - Title.mp4` filenames the universal music-video scraper understands.
- **Pluggable providers** — drop in a new source (Rumble, Vimeo, …) by subclassing `Provider` and registering it.

## Install

```bash
git clone https://github.com/jimmershere/tubular.git
cd tubular
pip install -e .
```

Requires Python 3.10+, `ffmpeg`, and `yt-dlp` (installed as a Python package via the dependency).

## Usage

```bash
tubular sync "https://open.spotify.com/playlist/<ID>" -v
tubular sync <ID> --output-dir ~/floor2-media/music-videos
tubular sync <ID> --strict-min-height              # skip tracks without 1080p+ instead of falling back
tubular sync <ID> --cookies-from-browser firefox   # for age-gated music videos
tubular providers
```

By default, tubular prefers 1080p+, falls back to 720p, and as a last resort accepts the best available height — logging which tier each track ended up at.

## Configuration

Optional `tubular.toml` (looked up in CWD, then `~/.config/tubular/config.toml`):

```toml
output_dir = "~/floor2-media/music-videos"
min_height = 1080
allow_fallback_height = false
fallback_height = 720
fallback_to_lyric = true       # accept lyric / fanedit videos when no official video exists
providers = ["youtube"]
search_per_track = 8
write_nfo = true
# cookies_from_browser = "firefox"
```

## How it ranks candidates

For each candidate, score is the sum of signals:

| Signal | Weight |
|---|---|
| Artist tokens present in video title | +3 (full) / +1 (partial) / -1.5 (missing) |
| Title token overlap (Jaccard) | up to +4 |
| Channel is `*VEVO` matching artist | +4 |
| Channel is the artist's name | +3 |
| Channel is `Artist - Topic` | +1.5 |
| Duration within ±10% / ±20% of Spotify track length | +3 / +1.5 |
| Duration wildly off (>2×) | -4 |
| Contains *official / music / video / hd* | +1 |
| Contains *lyric* / *fanedit* | +0.5 / +0.75 (if `fallback_to_lyric`) |
| Contains *cover / reaction / karaoke / instrumental* | -1.5 to -3 |
| View count | +0.4 × log₁₀(views) |

The top 6 ranked candidates are probed in order; the first that has a stream at `min_height`+ wins.

## Adding a provider

```python
from tubular.providers.base import Provider
from tubular.providers import registry
from tubular.models import Candidate, Track

class MyProvider(Provider):
    def search(self, track: Track, *, limit: int = 8) -> list[Candidate]:
        ...

registry.register("myprovider", MyProvider)
```

Then add `"myprovider"` to `providers` in `tubular.toml`.

## Kodi setup

1. Point Kodi at the output directory as a **Video** source with content type **Music videos** and the *Universal Music Video Scraper*.
2. Trigger a library update; the `.nfo` sidecars give it everything it needs.

## License

MIT
