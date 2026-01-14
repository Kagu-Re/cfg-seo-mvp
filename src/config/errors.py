"""
Custom exception classes for config validation with enhanced error messages.
"""
from __future__ import annotations
from typing import Optional
from pathlib import Path


class ConfigError(Exception):
    """Base exception for config-related errors."""
    
    def __init__(
        self,
        message: str,
        file_path: Optional[str] = None,
        line_number: Optional[int] = None,
        suggestion: Optional[str] = None,
    ):
        self.message = message
        self.file_path = file_path
        self.line_number = line_number
        self.suggestion = suggestion
        super().__init__(self._format_message())
    
    def _format_message(self) -> str:
        """Format error message with context."""
        parts = [self.message]
        
        if self.file_path:
            parts.append(f"File: {self.file_path}")
        if self.line_number:
            parts.append(f"Line: {self.line_number}")
        
        msg = " | ".join(parts)
        
        if self.suggestion:
            msg += f"\n💡 Suggestion: {self.suggestion}"
        
        return msg


class ValidationError(ConfigError):
    """Exception for validation errors with context."""
    pass


class TemplateError(ConfigError):
    """Exception for template-related errors."""
    pass


class GenerationError(ConfigError):
    """Exception for content generation errors."""
    pass
