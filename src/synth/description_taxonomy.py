from __future__ import annotations
from typing import Dict, List, Any, Optional
from random import Random

def load_description_taxonomy(config: Dict) -> Dict[str, Dict]:
    """Load shop description taxonomy from config."""
    return config.get("shop_descriptions", {})

def _select_component_by_trait(
    rng: Random,
    components: List[Dict],
    trait_value: int,
    inverted: bool = False
) -> Dict:
    """Select a component based on trait value (0-100)."""
    if inverted:
        trait_value = 100 - trait_value
    
    for comp in components:
        range_min, range_max = comp.get("trait_range", [0, 100])
        if range_min <= trait_value <= range_max:
            return comp
    
    # Fallback to first component
    return components[0] if components else {}

def _select_component_by_price_band(
    rng: Random,
    components: List[Dict],
    price_band: str
) -> Dict:
    """Select a component based on price band."""
    for comp in components:
        price_bands = comp.get("price_band", [])
        if price_band in price_bands:
            return comp
    
    # Fallback to first component
    return components[0] if components else {}

def _get_variant(rng: Random, component: Dict) -> str:
    """Get a variant from component, or use label as fallback."""
    variants = component.get("variants", [])
    if variants:
        return rng.choice(variants)
    return component.get("label", "")

def generate_front_description_components(
    rng: Random,
    taxonomy: Dict,
    traits: Dict[str, int],
    themes: List[str],
    signature_modifiers: Optional[List[str]] = None
) -> List[Dict[str, str]]:
    """Generate structured front description components."""
    front_tax = taxonomy.get("front", {})
    components = []
    
    # Appearance based on cleanliness
    cleanliness = traits.get("cleanliness", 50)
    appearance_components = front_tax.get("appearance", [])
    appearance_comp = _select_component_by_trait(rng, appearance_components, cleanliness)
    if appearance_comp:
        components.append({
            "category": "appearance",
            "text": _get_variant(rng, appearance_comp)
        })
    
    # Location based on tourist density
    tourist_density = traits.get("tourist_density", 50)
    location_components = front_tax.get("location", [])
    location_comp = _select_component_by_trait(rng, location_components, tourist_density)
    if location_comp:
        components.append({
            "category": "location",
            "text": _get_variant(rng, location_comp)
        })
    
    # Inject signature modifier (name modifier fact - D1.3)
    if signature_modifiers:
        modifier_text = rng.choice(signature_modifiers)
        components.append({
            "category": "signature",
            "text": modifier_text
        })
    
    return components

def generate_interior_description_components(
    rng: Random,
    taxonomy: Dict,
    traits: Dict[str, int],
    service_style: str
) -> List[Dict[str, str]]:
    """Generate structured interior description components."""
    interior_tax = taxonomy.get("interior", {})
    components = []
    
    # Cleanliness
    cleanliness = traits.get("cleanliness", 50)
    clean_components = interior_tax.get("cleanliness", [])
    clean_comp = _select_component_by_trait(rng, clean_components, cleanliness)
    if clean_comp:
        components.append({
            "category": "cleanliness",
            "text": _get_variant(rng, clean_comp)
        })
    
    # Seating based on seat comfort
    seat_comfort = traits.get("seat_comfort", 50)
    seating_components = interior_tax.get("seating", [])
    seating_comp = _select_component_by_trait(rng, seating_components, seat_comfort)
    if seating_comp:
        components.append({
            "category": "seating",
            "text": _get_variant(rng, seating_comp)
        })
    
    # Atmosphere based on noise level (inverted)
    noise_level = traits.get("noise_level", 50)
    atmosphere_components = interior_tax.get("atmosphere", [])
    atmosphere_comp = _select_component_by_trait(rng, atmosphere_components, noise_level, inverted=True)
    if atmosphere_comp:
        components.append({
            "category": "atmosphere",
            "text": _get_variant(rng, atmosphere_comp)
        })
    
    return components

def generate_kitchen_description_components(
    rng: Random,
    taxonomy: Dict,
    traits: Dict[str, int],
    specialties: List[str]
) -> List[Dict[str, str]]:
    """Generate structured kitchen description components."""
    kitchen_tax = taxonomy.get("kitchen", {})
    components = []
    
    # Condition based on cleanliness
    cleanliness = traits.get("cleanliness", 50)
    condition_components = kitchen_tax.get("condition", [])
    condition_comp = _select_component_by_trait(rng, condition_components, cleanliness)
    if condition_comp:
        components.append({
            "category": "condition",
            "text": _get_variant(rng, condition_comp)
        })
    
    # Efficiency based on speed service
    speed_service = traits.get("speed_service", 50)
    efficiency_components = kitchen_tax.get("efficiency", [])
    efficiency_comp = _select_component_by_trait(rng, efficiency_components, speed_service)
    if efficiency_comp:
        components.append({
            "category": "efficiency",
            "text": _get_variant(rng, efficiency_comp)
        })
    
    return components

def generate_ingredients_description_components(
    rng: Random,
    taxonomy: Dict,
    traits: Dict[str, int],
    price_band: str,
    specialties: List[str],
    signature_modifiers: Optional[List[str]] = None
) -> List[Dict[str, str]]:
    """Generate structured ingredients description components."""
    ingredients_tax = taxonomy.get("ingredients", {})
    components = []
    
    # Quality based on price band
    quality_components = ingredients_tax.get("quality", [])
    quality_comp = _select_component_by_price_band(rng, quality_components, price_band)
    if quality_comp:
        components.append({
            "category": "quality",
            "text": _get_variant(rng, quality_comp)
        })
    
    # Portions based on protein density
    protein_density = traits.get("protein_density", 50)
    portions_components = ingredients_tax.get("portions", [])
    portions_comp = _select_component_by_trait(rng, portions_components, protein_density)
    if portions_comp:
        components.append({
            "category": "portions",
            "text": _get_variant(rng, portions_comp)
        })
    
    # Preparation based on oiliness
    oiliness = traits.get("oiliness", 50)
    prep_components = ingredients_tax.get("preparation", [])
    prep_comp = _select_component_by_trait(rng, prep_components, oiliness)
    if prep_comp:
        components.append({
            "category": "preparation",
            "text": _get_variant(rng, prep_comp)
        })
    
    # Inject signature modifier if not already added in front (alternate location)
    # This ensures modifier phrases appear in descriptions
    if signature_modifiers and rng.random() < 0.3:  # 30% chance to add here too for variety
        modifier_text = rng.choice(signature_modifiers)
        components.append({
            "category": "signature",
            "text": modifier_text
        })
    
    return components
