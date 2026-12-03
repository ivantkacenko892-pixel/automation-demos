"""Sort files of a folder into sub-folders - safely, with a dry run and undo."""

from .core import Move, apply_moves, category_for, plan_moves, undo

__all__ = ["Move", "apply_moves", "category_for", "plan_moves", "undo"]
__version__ = "0.1.0"
