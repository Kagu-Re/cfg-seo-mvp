from __future__ import annotations
from dataclasses import dataclass
import re
from typing import Tuple

def keyword_density(text: str, keyword: str) -> float:
    if not text or not keyword:
        return 0.0
    tokens = re.findall(r"[a-zA-Z0-9]+", text.lower())
    if not tokens:
        return 0.0
    kw_tokens = re.findall(r"[a-zA-Z0-9]+", keyword.lower())
    if not kw_tokens:
        return 0.0
    # naive phrase count by substring in normalized text
    norm = " ".join(tokens)
    phrase = " ".join(kw_tokens)
    count = norm.count(phrase)
    return count / max(len(tokens), 1)

def has_keyword_in_title_and_h1(html: str, keyword: str) -> Tuple[bool, bool]:
    kw = keyword.lower()
    title_m = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    h1_m = re.search(r"<h1>(.*?)</h1>", html, re.IGNORECASE | re.DOTALL)
    title_ok = bool(title_m and kw in title_m.group(1).lower())
    h1_ok = bool(h1_m and kw in h1_m.group(1).lower())
    return title_ok, h1_ok
