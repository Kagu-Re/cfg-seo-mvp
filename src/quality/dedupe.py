from __future__ import annotations
import re
from typing import Set

def shingles(text: str, k: int = 5) -> Set[str]:
    tokens = re.findall(r"[a-zA-Z0-9]+", text.lower())
    return {" ".join(tokens[i:i+k]) for i in range(0, max(len(tokens)-k+1, 0))}

def jaccard(a: Set[str], b: Set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)
