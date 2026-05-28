"""Provider plugin interface.

Add a new source (Rumble, Vimeo, etc.) by subclassing Provider and registering
it. Each Provider returns a list of Candidate objects for a given Track.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Type

from ..models import Candidate, Track


class Provider(ABC):
    name: str = ""

    @abstractmethod
    def search(self, track: Track, *, limit: int = 8) -> list[Candidate]:
        ...


class ProviderRegistry:
    def __init__(self) -> None:
        self._registry: dict[str, Type[Provider]] = {}

    def register(self, name: str, cls: Type[Provider]) -> None:
        cls.name = name
        self._registry[name] = cls

    def get(self, name: str) -> Type[Provider]:
        if name not in self._registry:
            raise KeyError(f"No such provider: {name!r}. Known: {sorted(self._registry)}")
        return self._registry[name]

    def names(self) -> list[str]:
        return sorted(self._registry)


registry = ProviderRegistry()
