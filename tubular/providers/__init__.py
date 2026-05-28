from .base import Provider, ProviderRegistry, registry
from .youtube import YouTubeProvider

# Register built-in providers.
registry.register("youtube", YouTubeProvider)

__all__ = ["Provider", "ProviderRegistry", "registry"]
