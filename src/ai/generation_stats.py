"""
Track AI generation statistics (AI-generated vs fallback).
"""
from __future__ import annotations
from typing import Dict
from collections import defaultdict


class GenerationStats:
    """Track statistics for AI generation."""
    
    def __init__(self):
        self.stats: Dict[str, Dict[str, int]] = defaultdict(lambda: {"ai": 0, "fallback": 0, "error": 0})
    
    def record(self, category: str, success: bool, error: bool = False):
        """
        Record a generation attempt.
        
        Args:
            category: Category of generation (e.g., "menu_item", "shop_highlight", "review")
            success: True if AI generation succeeded, False if fallback was used
            error: True if there was an error (separate from fallback)
        """
        if error:
            self.stats[category]["error"] += 1
        elif success:
            self.stats[category]["ai"] += 1
        else:
            self.stats[category]["fallback"] += 1
    
    def get_stats(self) -> Dict[str, Dict[str, int]]:
        """Get current statistics."""
        return dict(self.stats)
    
    def get_summary(self) -> Dict[str, Dict[str, any]]:
        """Get summary statistics with percentages."""
        summary = {}
        for category, counts in self.stats.items():
            total = counts["ai"] + counts["fallback"] + counts["error"]
            if total > 0:
                summary[category] = {
                    **counts,
                    "total": total,
                    "ai_percent": (counts["ai"] / total) * 100,
                    "fallback_percent": (counts["fallback"] / total) * 100,
                    "error_percent": (counts["error"] / total) * 100,
                }
            else:
                summary[category] = {**counts, "total": 0, "ai_percent": 0, "fallback_percent": 0, "error_percent": 0}
        return summary
    
    def reset(self):
        """Reset all statistics."""
        self.stats.clear()


# Global stats instance
_stats = GenerationStats()


def get_stats() -> GenerationStats:
    """Get the global stats instance."""
    return _stats


def reset_stats():
    """Reset global stats."""
    _stats.reset()
