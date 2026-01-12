from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List
import json
from pathlib import Path

def write_manifest(path: Path, pages: List[Dict[str, Any]], quality: Dict[str, Any]) -> None:
    payload = {"pages": pages, "quality": quality}
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
