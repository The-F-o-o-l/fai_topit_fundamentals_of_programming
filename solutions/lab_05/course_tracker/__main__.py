"""Точка входа для запуска: python -m course_tracker."""

from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from course_tracker.cli import run_cli
else:
    from .cli import run_cli

if __name__ == "__main__":
    run_cli()
