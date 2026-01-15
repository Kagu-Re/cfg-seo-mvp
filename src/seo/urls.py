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

def campaign_ad_url(campaign_id: str, variation_id: str) -> str:
    """
    Generate URL for a campaign ad variation.
    
    Args:
        campaign_id: Campaign ID
        variation_id: Variation ID (e.g., "ad_000_headline_focus_item_unique-1")
    
    Returns:
        URL path for the ad (e.g., "/campaigns/{campaign_id}/ads/{variation_id}.html")
    """
    return f"/campaigns/{campaign_id}/ads/{variation_id}.html"

def campaign_landing_url(campaign_id: str, variation_id: str) -> str:
    """
    Generate URL for a campaign landing page variation.
    
    Args:
        campaign_id: Campaign ID
        variation_id: Variation ID (e.g., "landing_000_headline_focus")
    
    Returns:
        URL path for the landing page (e.g., "/campaigns/{campaign_id}/landing/{variation_id}.html")
    """
    return f"/campaigns/{campaign_id}/landing/{variation_id}.html"
