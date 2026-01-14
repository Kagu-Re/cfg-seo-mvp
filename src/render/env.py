from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict
from jinja2 import Environment, FileSystemLoader, select_autoescape

def make_env(templates_dir: str | Path) -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    
    # Add JSON filter for structured data
    def tojson_filter(obj: Any, indent: int = 2) -> str:
        """Convert object to JSON string."""
        return json.dumps(obj, indent=indent, ensure_ascii=False)
    
    env.filters["tojson"] = tojson_filter
    
    return env
