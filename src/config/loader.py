"""
Enhanced YAML loader with detailed error reporting.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, List
import yaml
from yaml import YAMLError
from difflib import get_close_matches

from src.config.errors import ConfigError


def _extract_line_number_from_error(error: Exception, file_content: str) -> Optional[int]:
    """
    Extract line number from YAML error message.
    
    YAML errors typically include line numbers in the format:
    - "line X: ..."
    - "at line X, column Y"
    """
    error_str = str(error)
    
    # Try to find line number patterns
    import re
    
    # Pattern 1: "line X:" or "line X,"
    match = re.search(r'line\s+(\d+)', error_str, re.IGNORECASE)
    if match:
        return int(match.group(1))
    
    # Pattern 2: "at line X"
    match = re.search(r'at\s+line\s+(\d+)', error_str, re.IGNORECASE)
    if match:
        return int(match.group(1))
    
    # Pattern 3: "X:Y:" (line:column format)
    match = re.search(r'^(\d+):\d+:', error_str)
    if match:
        return int(match.group(1))
    
    return None


def _get_context_lines(file_content: str, line_number: int, context_lines: int = 3) -> Tuple[list[str], int]:
    """
    Get surrounding lines for context.
    
    Returns:
        Tuple of (context_lines_list, start_line_number)
    """
    lines = file_content.split('\n')
    start_line = max(1, line_number - context_lines)
    end_line = min(len(lines), line_number + context_lines)
    
    context = []
    for i in range(start_line - 1, end_line):
        if i < len(lines):
            context.append(lines[i])
    
    return context, start_line


def suggest_similar_key(key: str, valid_keys: List[str], max_suggestions: int = 3) -> Optional[str]:
    """
    Suggest similar keys when a key is not found.
    
    Args:
        key: The invalid key
        valid_keys: List of valid keys
        max_suggestions: Maximum number of suggestions
    
    Returns:
        Formatted suggestion string or None if no good matches
    """
    if not valid_keys:
        return None
    
    # Use difflib to find close matches
    matches = get_close_matches(key, valid_keys, n=max_suggestions, cutoff=0.6)
    
    if not matches:
        return None
    
    if len(matches) == 1:
        return f"Did you mean '{matches[0]}'?"
    else:
        suggestions = "', '".join(matches)
        return f"Did you mean one of: '{suggestions}'?"


def _format_yaml_error(
    error: Exception,
    file_path: Path,
    file_content: str,
    suggestion: Optional[str] = None
) -> ConfigError:
    """
    Format YAML error with line number and context.
    """
    line_number = _extract_line_number_from_error(error, file_content)
    
    # Build error message
    error_msg = f"YAML parsing error: {str(error)}"
    
    # Add context if we have a line number
    context_info = ""
    if line_number:
        context_lines, start_line = _get_context_lines(file_content, line_number, context_lines=2)
        
        # Find the error line (0-indexed in list)
        error_line_idx = line_number - start_line
        
        context_info = "\n\nContext:\n"
        for i, line in enumerate(context_lines):
            line_num = start_line + i
            marker = ">>> " if i == error_line_idx else "    "
            context_info += f"{marker}{line_num:4d} | {line}\n"
    
    # Add suggestion if not provided
    if not suggestion:
        if "expected" in str(error).lower() or "mapping" in str(error).lower():
            suggestion = "Check indentation and ensure all keys are properly aligned"
        elif "duplicate" in str(error).lower():
            suggestion = "Remove duplicate keys - YAML keys must be unique"
        elif "tab" in str(error).lower():
            suggestion = "Replace tabs with spaces - YAML requires spaces for indentation"
        elif "unexpected" in str(error).lower():
            suggestion = "Check for missing colons, quotes, or incorrect syntax"
    
    return ConfigError(
        message=error_msg + context_info,
        file_path=str(file_path),
        line_number=line_number,
        suggestion=suggestion
    )


def load_yaml(path: str | Path, raise_on_error: bool = False) -> Dict[str, Any]:
    """
    Load YAML file with enhanced error reporting.
    
    Args:
        path: Path to YAML file
        raise_on_error: If True, raise ConfigError on parse errors. If False, return empty dict.
    
    Returns:
        Dictionary with YAML content
    
    Raises:
        FileNotFoundError: If file doesn't exist
        ConfigError: If YAML parsing fails and raise_on_error=True
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Config file not found: {p}")
    
    try:
        with p.open("r", encoding="utf-8") as f:
            file_content = f.read()
        
        # Reset file pointer for yaml.safe_load
        with p.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            return data or {}
            
    except YAMLError as e:
        # Read file content for context
        with p.open("r", encoding="utf-8") as f:
            file_content = f.read()
        
        config_error = _format_yaml_error(e, p, file_content)
        
        if raise_on_error:
            raise config_error
        else:
            # Log warning but return empty dict
            try:
                from src.cli.output import print_error, format_error_with_context
                print_error(
                    format_error_with_context(
                        "ConfigError",
                        config_error.message,
                        file_path=str(p),
                        line_number=config_error.line_number,
                        suggestion=config_error.suggestion
                    )
                )
            except ImportError:
                print(f"Error loading {p}: {config_error}")
            return {}
    
    except Exception as e:
        # Other errors (permissions, etc.)
        error_msg = f"Could not load config file: {e}"
        if raise_on_error:
            raise ConfigError(
                message=error_msg,
                file_path=str(p),
                suggestion="Check file permissions and ensure the file is readable"
            )
        else:
            try:
                from src.cli.output import print_error
                print_error(error_msg)
            except ImportError:
                print(f"Error: {error_msg}")
            return {}
