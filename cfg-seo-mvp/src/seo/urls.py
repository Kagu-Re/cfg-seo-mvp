from __future__ import annotations
from dataclasses import dataclass

def slugify(s: str) -> str:
    return "-".join("".join(ch.lower() if ch.isalnum() else " " for ch in s).split())

def home_url() -> str:
    return "/index.html"

def persona_hub_url(persona_id: str) -> str:
    return f"/personas/{persona_id}/index.html"

def keyword_page_url(persona_id: str, keyword_slug: str) -> str:
    return f"/personas/{persona_id}/{keyword_slug}/index.html"

def shop_detail_url(persona_id: str, place_id: str) -> str:
    return f"/personas/{persona_id}/shops/{place_id.lower()}.html"
