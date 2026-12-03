"""Find near-duplicate headlines (works for Latin and Cyrillic text)."""

from .core import find_clusters, similarity, unique_headlines

__all__ = ["find_clusters", "similarity", "unique_headlines"]
__version__ = "0.1.0"
