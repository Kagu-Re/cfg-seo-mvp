from __future__ import annotations
from typing import Dict, Optional, TYPE_CHECKING
from random import Random

if TYPE_CHECKING:
    from src.schema.models import ShopModifiers

def select_archetype(
    rng: Random,
    shop_traits: Dict[str, int],
    shop_modifiers: "ShopModifiers",
    taxonomy  # Taxonomy dataclass - avoid circular import
) -> Optional[str]:
    """
    Select a menu archetype for a shop based on traits and modifiers.
    Returns archetype_id or None if no archetypes available.
    """
    if not taxonomy.menu_archetypes or len(taxonomy.menu_archetypes) == 0:
        return None
    
    archetype_ids = list(taxonomy.menu_archetypes.keys())
    
    # Selection logic based on shop traits and modifiers
    # Priority order:
    # 1. High tourist_density → "tourist_classics"
    # 2. Vegetarian specialties/themes → "vegetarian_focus"
    # 3. Bamboo/herbal themes → prefer archetypes with light broths (tourist_classics or local_favorites)
    # 4. Default: first archetype (deterministic)
    
    tourist_density = shop_traits.get("tourist_density", 50)
    
    # Check for vegetarian focus
    has_vegetarian_theme = any("vegetarian" in theme.lower() for theme in shop_modifiers.themes)
    has_vegetarian_specialty = any("vegetarian" in spec.lower() for spec in shop_modifiers.specialties)
    
    if (has_vegetarian_theme or has_vegetarian_specialty) and "vegetarian_focus" in archetype_ids:
        return "vegetarian_focus"
    
    # High tourist density → tourist_classics
    if tourist_density >= 70 and "tourist_classics" in archetype_ids:
        return "tourist_classics"
    
    # Bamboo/herbal themes → prefer tourist_classics (light broths)
    has_herbal_theme = any("herbal" in theme.lower() or "bamboo" in theme.lower() 
                           for theme in shop_modifiers.themes)
    if has_herbal_theme and "tourist_classics" in archetype_ids:
        return "tourist_classics"
    
    # Default: deterministic selection (use shop traits as seed input for consistency)
    # Use a combination of traits to create a deterministic but varied selection
    selection_key = (tourist_density + shop_traits.get("cleanliness", 50)) % len(archetype_ids)
    return archetype_ids[selection_key]
