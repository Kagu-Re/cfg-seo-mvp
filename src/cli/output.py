"""
CLI output utilities for better user experience.

Provides colored output, progress bars, and formatted error messages.
"""
from __future__ import annotations
from typing import Optional, List, Dict, Any
from pathlib import Path

# Try to import rich for better output, fallback to basic
try:
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

# Try to import tqdm for progress bars, fallback to basic
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

# Fallback console
_console = None
if RICH_AVAILABLE:
    _console = Console()


def get_console():
    """Get console instance (rich if available, None otherwise)."""
    return _console if RICH_AVAILABLE else None


def print_success(message: str):
    """Print success message (green)."""
    if RICH_AVAILABLE and _console:
        try:
            _console.print(f"[green][OK] {message}[/green]")
        except Exception:
            print(f"[OK] {message}")
    else:
        print(f"[OK] {message}")


def print_error(message: str, details: Optional[str] = None):
    """Print error message (red) with optional details."""
    if RICH_AVAILABLE and _console:
        try:
            _console.print(f"[red][ERROR] {message}[/red]")
            if details:
                _console.print(f"[dim]{details}[/dim]")
        except Exception:
            print(f"[ERROR] {message}")
            if details:
                print(f"  {details}")
    else:
        print(f"[ERROR] {message}")
        if details:
            print(f"  {details}")


def print_warning(message: str, details: Optional[str] = None):
    """Print warning message (yellow)."""
    if RICH_AVAILABLE and _console:
        try:
            _console.print(f"[yellow][WARN] {message}[/yellow]")
            if details:
                _console.print(f"[dim]{details}[/dim]")
        except Exception:
            print(f"[WARN] {message}")
            if details:
                print(f"  {details}")
    else:
        print(f"[WARN] {message}")
        if details:
            print(f"  {details}")


def print_info(message: str):
    """Print info message."""
    if RICH_AVAILABLE and _console:
        try:
            _console.print(f"[blue][INFO] {message}[/blue]")
        except Exception:
            print(f"[INFO] {message}")
    else:
        print(f"[INFO] {message}")


def format_error_with_context(
    error_type: str,
    message: str,
    file_path: Optional[str] = None,
    line_number: Optional[int] = None,
    suggestion: Optional[str] = None,
) -> str:
    """
    Format error message with context.
    
    Args:
        error_type: Type of error (e.g., "ConfigError", "ValidationError")
        message: Error message
        file_path: Path to file with error
        line_number: Line number (if applicable)
        suggestion: Suggested fix
    
    Returns:
        Formatted error string
    """
    parts = []
    
    if file_path:
        parts.append(f"File: {file_path}")
    if line_number:
        parts.append(f"Line: {line_number}")
    
    error_msg = f"{error_type}: {message}"
    if parts:
        error_msg += f" ({', '.join(parts)})"
    
    if suggestion:
        error_msg += f"\n[Suggestion] {suggestion}"
    
    return error_msg


def show_error_table(errors: List[Dict[str, Any]]):
    """Display errors in a formatted table."""
    if RICH_AVAILABLE and _console and errors:
        table = Table(title="Errors", show_header=True, header_style="bold red")
        table.add_column("File", style="cyan")
        table.add_column("Line", justify="right", style="yellow")
        table.add_column("Error", style="red")
        table.add_column("Details", style="dim")
        
        for error in errors[:20]:  # Limit to 20 for readability
            file_path = error.get("file", "N/A")
            line = str(error.get("line", "N/A"))
            error_msg = error.get("error", "Unknown error")
            details = error.get("details", "")
            
            table.add_row(file_path, line, error_msg, details)
        
        _console.print(table)
        
        if len(errors) > 20:
            _console.print(f"[dim]... and {len(errors) - 20} more errors[/dim]")
    else:
        # Fallback: simple text output
        for i, error in enumerate(errors[:20], 1):
            file_path = error.get("file", "N/A")
            line = error.get("line", "N/A")
            error_msg = error.get("error", "Unknown error")
            print(f"{i}. {file_path}:{line} - {error_msg}")


class ProgressBar:
    """Progress bar wrapper that works with tqdm, rich, or fallback."""
    
    def __init__(self, total: int, description: str = "Processing"):
        self.total = total
        self.description = description
        self.current = 0
        
        if TQDM_AVAILABLE:
            self.bar = tqdm(total=total, desc=description, unit="item")
            self.use_tqdm = True
        elif RICH_AVAILABLE and _console:
            self.progress = Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                TimeElapsedColumn(),
                console=_console,
            )
            self.task_id = None
            self.use_rich = True
            self.use_tqdm = False
        else:
            self.use_rich = False
            self.use_tqdm = False
    
    def __enter__(self):
        if self.use_tqdm:
            return self.bar.__enter__()
        elif self.use_rich:
            self.progress.__enter__()
            self.task_id = self.progress.add_task(self.description, total=self.total)
            return self
        else:
            print(f"{self.description}... (0/{self.total})")
            return self
    
    def __exit__(self, *args):
        if self.use_tqdm:
            self.bar.__exit__(*args)
        elif self.use_rich:
            self.progress.__exit__(*args)
        else:
            print(f"{self.description} complete ({self.current}/{self.total})")
    
    def update(self, n: int = 1):
        """Update progress by n items."""
        if self.use_tqdm:
            self.bar.update(n)
        elif self.use_rich:
            self.progress.update(self.task_id, advance=n)
        else:
            self.current += n
            if self.current % max(1, self.total // 10) == 0 or self.current == self.total:
                print(f"{self.description}... ({self.current}/{self.total})")


def create_progress_bar(total: int, description: str = "Processing") -> ProgressBar:
    """
    Create a progress bar.
    
    Returns:
        ProgressBar instance (context manager)
    """
    return ProgressBar(total, description)


def print_summary(stats: Dict[str, Any]):
    """Print summary statistics in a formatted panel."""
    if RICH_AVAILABLE and _console:
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column(style="cyan", justify="right")
        table.add_column(style="white")
        
        for key, value in stats.items():
            table.add_row(key.replace("_", " ").title() + ":", str(value))
        
        _console.print(Panel(table, title="Summary", border_style="blue"))
    else:
        print("\nSummary:")
        for key, value in stats.items():
            print(f"  {key.replace('_', ' ').title()}: {value}")
