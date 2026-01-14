"""
Meta description generator for SEO optimization.

Generates unique, keyword-rich meta descriptions (150-160 characters)
for all page types with persona-specific language.
"""
from __future__ import annotations
from typing import Dict, Any, Optional, List
import hashlib


def generate_meta_description(
    page: Dict[str, Any],
    keyword: Optional[str] = None,
    persona: Optional[Dict[str, Any]] = None,
    city: Optional[str] = None,
    shop: Optional[Dict[str, Any]] = None,
    shops: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """
    Generate a unique meta description for a page.
    
    Args:
        page: Page context dictionary with title, h1, primary_keyword, etc.
        keyword: Primary keyword for the page (optional, falls back to page.primary_keyword)
        persona: Persona dictionary with language_style (optional)
        city: City name (optional)
        shop: Shop dictionary for shop detail pages (optional)
        shops: List of shop dictionaries for feed pages (optional)
    
    Returns:
        Meta description string (150-160 characters)
    """
    # Extract keyword
    primary_keyword = keyword or page.get("primary_keyword", "")
    
    # Extract persona language style if available
    persona_tone = None
    persona_adjectives = []
    if persona:
        language_style = persona.get("language_style", {})
        persona_tone = language_style.get("tone", "")
        persona_adjectives = language_style.get("preferred_adjectives", [])
    
    # Determine page type and generate accordingly
    page_title = page.get("title", "")
    page_h1 = page.get("h1", "")
    
    # Shop detail page
    if shop:
        return _generate_shop_meta_description(
            shop, primary_keyword, persona_adjectives, city
        )
    
    # Keyword feed page (with shops)
    if shops and primary_keyword:
        return _generate_feed_meta_description(
            primary_keyword, shops, persona_adjectives, city, persona_tone
        )
    
    # Persona hub page
    if "hub" in page_title.lower() or "hub" in page_h1.lower():
        return _generate_hub_meta_description(
            persona, primary_keyword, city
        )
    
    # Home page or fallback
    if not primary_keyword:
        return _generate_home_meta_description(city)
    
    # Generic keyword page fallback
    return _generate_generic_meta_description(primary_keyword, city, persona_tone)


def _generate_shop_meta_description(
    shop: Dict[str, Any],
    keyword: str,
    persona_adjectives: List[str],
    city: Optional[str],
) -> str:
    """Generate meta description for shop detail page."""
    shop_name = shop.get("name", "Noodle shop")
    area = shop.get("area", "")
    price_band = shop.get("price_band", "")
    
    # Use persona adjectives if available
    if persona_adjectives:
        adj = persona_adjectives[0] if persona_adjectives else "authentic"
    else:
        adj = "authentic"
    
    # Build description with keyword
    if keyword:
        if area and city:
            desc = f"{adj.capitalize()} {keyword} at {shop_name} in {area}, {city}. {price_band} prices, signature dishes, and reviews."
        elif city:
            desc = f"{adj.capitalize()} {keyword} at {shop_name} in {city}. {price_band} prices, signature dishes, and reviews."
        else:
            desc = f"{adj.capitalize()} {keyword} at {shop_name}. {price_band} prices, signature dishes, and reviews."
    else:
        if area and city:
            desc = f"{adj.capitalize()} noodle shop {shop_name} in {area}, {city}. {price_band} prices, signature dishes, and reviews."
        elif city:
            desc = f"{adj.capitalize()} noodle shop {shop_name} in {city}. {price_band} prices, signature dishes, and reviews."
        else:
            desc = f"{adj.capitalize()} noodle shop {shop_name}. {price_band} prices, signature dishes, and reviews."
    
    # Ensure length is 150-160 chars
    return _trim_to_length(desc, 150, 160)


def _generate_feed_meta_description(
    keyword: str,
    shops: List[Dict[str, Any]],
    persona_adjectives: List[str],
    city: Optional[str],
    persona_tone: Optional[str],
) -> str:
    """Generate meta description for keyword feed page."""
    shop_count = len(shops)
    
    # Use persona adjectives if available
    if persona_adjectives:
        adj = persona_adjectives[0] if persona_adjectives else "top"
    else:
        adj = "top"
    
    # Build description
    if city:
        desc = f"{adj.capitalize()} {keyword} in {city}. Discover {shop_count} recommended noodle shops with reviews, prices, and signature dishes."
    else:
        desc = f"{adj.capitalize()} {keyword}. Discover {shop_count} recommended noodle shops with reviews, prices, and signature dishes."
    
    # Ensure length
    return _trim_to_length(desc, 150, 160)


def _generate_hub_meta_description(
    persona: Optional[Dict[str, Any]],
    keyword: str,
    city: Optional[str],
) -> str:
    """Generate meta description for persona hub page."""
    persona_title = persona.get("title", "Noodle shops") if persona else "Noodle shops"
    persona_tagline = persona.get("tagline", "") if persona else ""
    
    if city:
        desc = f"{persona_title} in {city}. {persona_tagline} Browse curated noodle shop recommendations."
    else:
        desc = f"{persona_title}. {persona_tagline} Browse curated noodle shop recommendations."
    
    return _trim_to_length(desc, 150, 160)


def _generate_home_meta_description(city: Optional[str]) -> str:
    """Generate meta description for home page."""
    if city:
        desc = f"Discover the best noodle shops in {city}. Curated recommendations for different traveler personas with reviews, prices, and signature dishes."
    else:
        desc = "Discover the best noodle shops. Curated recommendations for different traveler personas with reviews, prices, and signature dishes."
    
    return _trim_to_length(desc, 150, 160)


def _generate_generic_meta_description(
    keyword: str,
    city: Optional[str],
    persona_tone: Optional[str],
) -> str:
    """Generate generic meta description for keyword page."""
    if city:
        desc = f"Find {keyword} in {city}. Curated noodle shop recommendations with reviews, prices, and signature dishes."
    else:
        desc = f"Find {keyword}. Curated noodle shop recommendations with reviews, prices, and signature dishes."
    
    return _trim_to_length(desc, 150, 160)


def _trim_to_length(text: str, min_length: int, max_length: int) -> str:
    """
    Trim text to fit within length constraints.
    
    Args:
        text: Text to trim
        min_length: Minimum length (preferred)
        max_length: Maximum length (hard limit)
    
    Returns:
        Trimmed text within length constraints
    """
    # Remove extra whitespace
    text = " ".join(text.split())
    
    # If too long, trim at word boundary
    if len(text) > max_length:
        text = text[:max_length].rsplit(" ", 1)[0]
        # Add ellipsis if significantly shorter
        if len(text) < max_length - 10:
            text += "..."
    
    # If too short, expand with additional context
    while len(text) < min_length:
        # Add filler phrases to reach minimum length
        fillers = [
            " Discover authentic flavors.",
            " Browse curated recommendations.",
            " Find the perfect spot.",
            " Explore local favorites.",
            " See reviews and ratings.",
            " Check prices and menus.",
        ]
        added = False
        for filler in fillers:
            if len(text + filler) <= max_length:
                text += filler
                added = True
                if len(text) >= min_length:
                    break
        # If we can't add more without exceeding max, break
        if not added:
            break
    
    # Final trim if still too long
    if len(text) > max_length:
        text = text[:max_length].rsplit(" ", 1)[0]
    
    return text


def generate_unique_meta_description(
    base_description: str,
    unique_id: str,
    max_variations: int = 10,
) -> str:
    """
    Generate a unique variation of a meta description using a unique ID.
    
    This helps ensure uniqueness across pages with similar content.
    
    Args:
        base_description: Base meta description
        unique_id: Unique identifier (e.g., shop.place_id, page path)
        max_variations: Maximum number of variations to try
    
    Returns:
        Unique meta description variation
    """
    # Create hash from unique_id to deterministically select variation
    hash_bytes = hashlib.md5(unique_id.encode()).digest()
    # Use different parts of hash for different selections
    ending_index = hash_bytes[0] % 10
    modifier_index = hash_bytes[1] % 5
    position_index = hash_bytes[2] % 3
    
    # Expanded variation: adjust ending phrases and add modifiers
    endings = [
        "Discover authentic flavors and local favorites.",
        "Explore reviews, prices, and signature dishes.",
        "Find the perfect spot for your next meal.",
        "Browse curated recommendations with detailed reviews.",
        "Compare prices, reviews, and signature dishes.",
        "Read reviews and see menu highlights.",
        "Check ratings, prices, and popular dishes.",
        "View detailed reviews and recommendations.",
        "See top-rated options with full details.",
        "Browse verified reviews and pricing info.",
    ]
    
    # Modifiers to add variety
    modifiers = [
        "",
        " Top-rated",
        " Highly recommended",
        " Popular",
        " Best",
    ]
    
    # Position variations
    position_patterns = [
        "before_end",  # Insert before last sentence
        "at_end",      # Append at end
        "middle",      # Insert in middle if possible
    ]
    
    # Remove existing ending if it matches a pattern
    base = base_description
    for ending in endings:
        if base.endswith(ending):
            base = base[:-len(ending)].rstrip()
            break
    
    # Select variation components
    modifier = modifiers[modifier_index]
    ending = endings[ending_index]
    position = position_patterns[position_index]
    
    # Build combined description based on position
    if position == "before_end" and "." in base:
        parts = base.rsplit(".", 1)
        if modifier:
            combined = f"{parts[0]}{modifier}. {parts[1] if len(parts) > 1 else ''} {ending}".strip()
        else:
            combined = f"{parts[0]}. {parts[1] if len(parts) > 1 else ''} {ending}".strip()
    elif position == "middle" and "." in base and len(base) > 50:
        # Insert in middle (after first sentence)
        parts = base.split(".", 1)
        if len(parts) > 1:
            combined = f"{parts[0]}.{modifier} {parts[1]} {ending}".strip()
        else:
            combined = f"{base}{modifier}. {ending}"
    else:
        # at_end
        if modifier:
            combined = f"{base}{modifier}. {ending}"
        else:
            combined = f"{base}. {ending}"
    
    return _trim_to_length(combined, 150, 160)
