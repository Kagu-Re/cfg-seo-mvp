"""
Title tag optimizer for SEO.

Generates optimized, keyword-rich title tags (max 60 characters)
with compelling, click-worthy text.
"""
from __future__ import annotations
from typing import Dict, Any, Optional


def optimize_title(
    base_title: str,
    primary_keyword: Optional[str] = None,
    city: Optional[str] = None,
    persona: Optional[Dict[str, Any]] = None,
    shop: Optional[Dict[str, Any]] = None,
    page_type: str = "generic",
) -> str:
    """
    Optimize a title tag for SEO.
    
    Args:
        base_title: Original title
        primary_keyword: Primary keyword for the page (optional)
        city: City name (optional)
        persona: Persona dictionary (optional)
        shop: Shop dictionary for shop detail pages (optional)
        page_type: Type of page ("home", "hub", "feed", "shop", "generic")
    
    Returns:
        Optimized title (max 60 characters)
    """
    # Determine page type if not specified
    if not page_type or page_type == "generic":
        page_type = _detect_page_type(base_title, shop)
    
    # Generate optimized title based on page type
    if page_type == "home":
        return _optimize_home_title(city)
    elif page_type == "hub":
        return _optimize_hub_title(persona, city)
    elif page_type == "feed":
        return _optimize_feed_title(primary_keyword, city, persona)
    elif page_type == "shop":
        return _optimize_shop_title(shop, primary_keyword, city, persona)
    else:
        return _optimize_generic_title(base_title, primary_keyword, city)


def _detect_page_type(base_title: str, shop: Optional[Dict[str, Any]]) -> str:
    """Detect page type from title or context."""
    if shop:
        return "shop"
    if "hub" in base_title.lower():
        return "hub"
    if "home" in base_title.lower() or base_title.endswith("— Home"):
        return "home"
    return "feed"


def _optimize_home_title(city: Optional[str]) -> str:
    """Optimize home page title."""
    if city:
        title = f"Best Noodle Shops in {city} | Curated Guide"
    else:
        title = "Best Noodle Shops | Curated Guide"
    
    return _trim_to_60(title)


def _optimize_hub_title(persona: Optional[Dict[str, Any]], city: Optional[str]) -> str:
    """Optimize persona hub page title."""
    persona_title = persona.get("title", "Noodle Shops") if persona else "Noodle Shops"
    
    # Shorten persona title if needed
    if len(persona_title) > 25:
        # Use first part or abbreviation
        persona_title = persona_title.split()[0] if persona_title.split() else persona_title
    
    if city:
        title = f"{persona_title} in {city} | Guide"
    else:
        title = f"{persona_title} | Guide"
    
    return _trim_to_60(title)


def _optimize_feed_title(
    keyword: Optional[str],
    city: Optional[str],
    persona: Optional[Dict[str, Any]],
) -> str:
    """Optimize keyword feed page title."""
    if not keyword:
        return "Noodle Shops | Guide"
    
    # Ensure keyword is at the start for SEO
    if city:
        # Format: "Keyword in City | Persona"
        persona_title = ""
        if persona:
            # Use short persona identifier
            persona_id = persona.get("id", "")
            if persona_id:
                # Convert "nomad_focus" -> "Nomad"
                persona_words = persona_id.split("_")
                persona_title = persona_words[0].capitalize() if persona_words else ""
        
        if persona_title:
            title = f"{keyword} in {city} | {persona_title}"
        else:
            title = f"{keyword} in {city}"
    else:
        title = keyword
    
    return _trim_to_60(title)


def _optimize_shop_title(
    shop: Optional[Dict[str, Any]],
    keyword: Optional[str],
    city: Optional[str],
    persona: Optional[Dict[str, Any]],
) -> str:
    """Optimize shop detail page title."""
    if not shop:
        return "Noodle Shop | Guide"
    
    shop_name = shop.get("name", "Noodle Shop")
    area = shop.get("area", "")
    
    # Prioritize: Shop Name + Keyword + Location
    if keyword:
        if area and city:
            title = f"{shop_name} | {keyword} in {area}, {city}"
        elif city:
            title = f"{shop_name} | {keyword} in {city}"
        else:
            title = f"{shop_name} | {keyword}"
    else:
        if area and city:
            title = f"{shop_name} | {area}, {city}"
        elif city:
            title = f"{shop_name} | {city}"
        else:
            title = shop_name
    
    return _trim_to_60(title)


def _optimize_generic_title(
    base_title: str,
    keyword: Optional[str],
    city: Optional[str],
) -> str:
    """Optimize generic page title."""
    if keyword:
        if city:
            title = f"{keyword} in {city}"
        else:
            title = keyword
    else:
        title = base_title
    
    return _trim_to_60(title)


def _trim_to_60(text: str) -> str:
    """
    Trim text to 60 characters (SEO best practice).
    
    Args:
        text: Text to trim
    
    Returns:
        Text trimmed to 60 characters (at word boundary if possible)
    """
    # Remove extra whitespace
    text = " ".join(text.split())
    
    # If within limit, return as-is
    if len(text) <= 60:
        return text
    
    # Trim at word boundary
    trimmed = text[:60].rsplit(" ", 1)[0]
    
    # If trimmed is too short, use first 57 chars + "..."
    if len(trimmed) < 50:
        trimmed = text[:57].rstrip() + "..."
    
    return trimmed
