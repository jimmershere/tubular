from __future__ import annotations

import logging
import re
import unicodedata
from typing import Iterable

log = logging.getLogger("tubular")


_SAFE_CHARS = re.compile(r"[^\w\s\-.,'()&!]+", re.UNICODE)
_WS = re.compile(r"\s+")


def sanitize_filename(name: str, max_len: int = 180) -> str:
    """Return a filename-safe version of `name` while keeping it human-readable."""
    name = unicodedata.normalize("NFKC", name)
    name = name.replace("/", "-").replace("\\", "-").replace(":", " -")
    name = _SAFE_CHARS.sub("", name)
    name = _WS.sub(" ", name).strip(" .")
    if not name:
        name = "untitled"
    if len(name) > max_len:
        name = name[:max_len].rstrip(" .")
    return name


_NORM_RE = re.compile(r"[^a-z0-9]+")


def normalize(s: str) -> str:
    """Lowercased alphanumeric form for fuzzy matching."""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return _NORM_RE.sub(" ", s.lower()).strip()


def token_set(s: str) -> set[str]:
    return {t for t in normalize(s).split() if t}


def jaccard(a: Iterable[str], b: Iterable[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)
