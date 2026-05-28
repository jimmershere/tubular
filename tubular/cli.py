from __future__ import annotations

import argparse
import logging
import sys
from collections import Counter
from pathlib import Path

from .config import Config
from .sync import sync_playlist


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tubular",
        description="Sync a Spotify playlist to a Kodi library of 1080p+ music videos.",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sync", help="Download music videos for every track in a Spotify playlist.")
    s.add_argument("playlist", help="Spotify playlist URL, URI, or ID.")
    s.add_argument("--output-dir", type=Path, help="Override config output dir.")
    s.add_argument("--config", type=Path, help="Path to a tubular.toml config file.")
    s.add_argument("--min-height", type=int, help="Preferred minimum video height (px). Default 1080.")
    s.add_argument("--strict-min-height", action="store_true",
                   help="Refuse to download anything below --min-height (skip the track instead).")
    s.add_argument("--no-fallback", action="store_true",
                   help="Equivalent to --strict-min-height.")
    s.add_argument("--cookies-from-browser",
                   help="Use cookies from a browser (e.g. firefox) for age-gated content.")
    s.add_argument("--verbose", "-v", action="count", default=0)

    sub.add_parser("providers", help="List available source providers.")

    return p


def _configure_logging(verbosity: int) -> None:
    level = logging.WARNING
    if verbosity == 1:
        level = logging.INFO
    elif verbosity >= 2:
        level = logging.DEBUG
    logging.basicConfig(
        level=level, format="%(asctime)s %(levelname)-5s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    _configure_logging(getattr(args, "verbose", 0))

    if args.cmd == "providers":
        from .providers import registry
        for name in registry.names():
            print(name)
        return 0

    cfg = Config.load(getattr(args, "config", None))
    if args.output_dir:
        cfg.output_dir = args.output_dir
    if args.min_height:
        cfg.min_height = args.min_height
    if args.strict_min_height or args.no_fallback:
        cfg.strict_min_height = True
        cfg.allow_best_available = False
    if args.cookies_from_browser:
        cfg.cookies_from_browser = args.cookies_from_browser

    results = sync_playlist(args.playlist, cfg)
    counts = Counter(r.status for r in results)
    print()
    print(f"Summary: {dict(counts)}  →  {cfg.output_dir}")
    failures = [r for r in results if r.status in ("failed", "no-candidate")]
    if failures:
        print(f"\nUnresolved ({len(failures)}):")
        for r in failures:
            print(f"  - {r.track.display}: {r.status} ({r.message})")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
