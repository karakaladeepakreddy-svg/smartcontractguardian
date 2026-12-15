# utils/print_utils.py
import sys
import threading
import time
from typing import Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn

# Windows terminals and redirected output can default to cp1252, which cannot
# render the status symbols used throughout the CLI.  Configure text streams
# once before Rich (or any local Console instances) writes to them.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")

console = Console(legacy_windows=False)
_live_lock = threading.Lock()


class _SafeProgress:
    """Thread-safe Progress wrapper that avoids Rich LiveError across concurrent jobs."""

    def __init__(self, *columns, **kwargs):
        self._columns = columns
        self._kwargs = kwargs
        self._progress = None

    def __enter__(self):
        with _live_lock:
            already_active = getattr(console, "_live", None) is not None
            self._progress = Progress(*self._columns, **self._kwargs, disable=already_active)
            return self._progress.__enter__()

    def __exit__(self, exc_type, exc_val, exc_tb):
        with _live_lock:
            if self._progress is not None:
                return self._progress.__exit__(exc_type, exc_val, exc_tb)
            return None

def print_header(text: str):
    """Print a section header with formatting"""
    console.print(f"\n[bold blue]== {text} ==[/bold blue]")

def print_step(text: str):
    """Print a step indicator"""
    console.print(f"[green]→[/green] {text}")

def print_warning(text: str):
    """Print a warning message"""
    console.print(f"[yellow]⚠ {text}[/yellow]")

def print_error(text: str):
    """Print an error message"""
    console.print(f"[red]✗ {text}[/red]")

def print_success(text: str):
    """Print a success message"""
    console.print(f"[green]✓ {text}[/green]")

def create_progress_spinner(text: str) -> _SafeProgress:
    """Create a spinner progress bar"""
    return _SafeProgress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        TimeElapsedColumn(),
        console=console
    )

def create_progress_bar(text: str) -> _SafeProgress:
    """Create a standard progress bar"""
    return _SafeProgress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console
    )
