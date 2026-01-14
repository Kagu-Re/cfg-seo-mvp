"""
Progress tracking for AI generation with queue status.
"""
from __future__ import annotations
from typing import Optional, Callable
from datetime import datetime
import sys


class ProgressTracker:
    """Track progress of AI generation jobs."""
    
    def __init__(self, total: int, job_type: str = "AI generation"):
        """
        Initialize progress tracker.
        
        Args:
            total: Total number of jobs
            job_type: Type of job being tracked (e.g., "menu_item", "shop_description")
        """
        self.total = total
        self.current = 0
        self.job_type = job_type
        self.start_time = datetime.now()
        self.last_update_time = datetime.now()
    
    def update(self, n: int = 1, status: Optional[str] = None):
        """
        Update progress.
        
        Args:
            n: Number of items completed (default: 1)
            status: Optional status message
        """
        self.current += n
        self.last_update_time = datetime.now()
        self._print_status(status)
    
    def _print_status(self, status: Optional[str] = None):
        """Print current status."""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        rate = self.current / elapsed if elapsed > 0 else 0
        remaining = self.total - self.current
        eta_seconds = remaining / rate if rate > 0 else 0
        
        status_line = f"[{self.job_type}] {self.current}/{self.total} completed"
        if status:
            status_line += f" - {status}"
        status_line += f" | Queue: {remaining} left"
        if rate > 0:
            status_line += f" | Rate: {rate:.1f}/s | ETA: {eta_seconds:.0f}s"
        
        # Print on same line with carriage return
        print(f"\r{status_line}", end="", file=sys.stderr, flush=True)
    
    def finish(self):
        """Mark tracking as complete."""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        print(f"\n[{self.job_type}] Completed {self.total}/{self.total} in {elapsed:.1f}s", file=sys.stderr)


def track_enhancement(
    func: Callable,
    tracker: Optional[ProgressTracker] = None,
    status_fn: Optional[Callable] = None
):
    """
    Decorator to track enhancement function calls.
    
    Args:
        func: Enhancement function to wrap
        tracker: ProgressTracker instance
        status_fn: Function to generate status message from function args
    """
    def wrapper(*args, **kwargs):
        if tracker:
            status = status_fn(*args, **kwargs) if status_fn else None
            result = func(*args, **kwargs)
            tracker.update(1, status)
            return result
        else:
            return func(*args, **kwargs)
    return wrapper
