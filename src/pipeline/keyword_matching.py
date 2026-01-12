"""
Helper functions for matching shops to keywords for AI enhancement.
"""
from __future__ import annotations
from typing import Optional, List
from src.schema.models import Shop


def find_best_keyword_for_shop(shop: Shop, keywords: List[str], areas: List[str]) -> Optional[str]:
    """
    Find the best matching keyword for a shop from a list of keywords.
    
    Priority:
    1. Keywords that match the shop's area
    2. Keywords that match the shop's price band (for budget keywords)
    3. First keyword from the list (default)
    
    Args:
        shop: Shop object
        keywords: List of keywords to choose from
        areas: List of available areas
    
    Returns:
        Best matching keyword, or first keyword if no match, or None if empty
    """
    if not keywords:
        return None
    
    shop_area_lower = shop.area.lower()
    shop_price = shop.price_band
    
    # Priority 1: Match by area
    for kw in keywords:
        kw_lower = kw.lower()
        if shop_area_lower in kw_lower or any(area.lower() in kw_lower for area in areas if area.lower() == shop_area_lower):
            return kw
    
    # Priority 2: Match by price (for budget keywords)
    if shop_price == "$":
        for kw in keywords:
            if "cheap" in kw.lower() or "budget" in kw.lower():
                return kw
    
    # Priority 3: Default to first keyword
    return keywords[0]
