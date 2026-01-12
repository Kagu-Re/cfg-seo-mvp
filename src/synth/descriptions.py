from __future__ import annotations
from typing import Dict, List, Optional, Any
from random import Random
from src.schema.models import ShopModifiers, Shop, TraitEstimate, ShopDescriptions, DescriptionBlock
from src.synth.description_taxonomy import (
    load_description_taxonomy,
    generate_front_description_components,
    generate_interior_description_components,
    generate_kitchen_description_components,
    generate_ingredients_description_components
)

def generate_shop_descriptions(
    rng: Random,
    shop: Shop,
    modifiers: ShopModifiers,
    description_taxonomy: Optional[Dict] = None
) -> ShopDescriptions:
    """Generate detailed shop descriptions using taxonomy or fallback to templates. Always returns structured format."""
    traits = shop.truth_traits
    
    if description_taxonomy:
        # Use taxonomy-based generation (already returns List[Dict[str, str]])
        # D1.2: Inject signature_modifiers into descriptions
        front_components_dict = generate_front_description_components(
            rng, description_taxonomy, traits, modifiers.themes, modifiers.signature_modifiers
        )
        interior_components_dict = generate_interior_description_components(
            rng, description_taxonomy, traits, shop.service_style
        )
        kitchen_components_dict = generate_kitchen_description_components(
            rng, description_taxonomy, traits, modifiers.specialties
        )
        ingredients_components_dict = generate_ingredients_description_components(
            rng, description_taxonomy, traits, shop.price_band, modifiers.specialties, modifiers.signature_modifiers
        )
        
        # D1.3: Ensure we have shop-specific facts (name modifier, area/service, traits)
        # Add area/service_style fact to interior if not present
        area_service_fact = f"Located in {shop.area} with {shop.service_style} service style"
        has_area_fact = any("area" in comp.get("category", "") or shop.area.lower() in comp.get("text", "").lower() for comp in interior_components_dict)
        if not has_area_fact:
            interior_components_dict.append({
                "category": "service_style",
                "text": area_service_fact
            })
        
        # Convert Dict format to DescriptionBlock objects
        front_blocks = [DescriptionBlock(category=comp.get("category", "general"), text=comp.get("text", "")) for comp in front_components_dict]
        interior_blocks = [DescriptionBlock(category=comp.get("category", "general"), text=comp.get("text", "")) for comp in interior_components_dict]
        kitchen_blocks = [DescriptionBlock(category=comp.get("category", "general"), text=comp.get("text", "")) for comp in kitchen_components_dict]
        ingredients_blocks = [DescriptionBlock(category=comp.get("category", "general"), text=comp.get("text", "")) for comp in ingredients_components_dict]
        
        return ShopDescriptions(
            front=front_blocks,
            interior=interior_blocks,
            kitchen=kitchen_blocks,
            ingredients=ingredients_blocks
        )
    else:
        # Fallback to old template-based generation (convert strings to DescriptionBlock)
        front_desc = _generate_front_description(rng, shop, traits, modifiers)
        interior_desc = _generate_interior_description(rng, shop, traits, modifiers)
        kitchen_desc = _generate_kitchen_description(rng, shop, traits, modifiers)
        ingredients_desc = _generate_ingredients_description(rng, shop, traits, modifiers)
        
        return ShopDescriptions(
            front=[DescriptionBlock(category="general", text=front_desc)] if front_desc else [],
            interior=[DescriptionBlock(category="general", text=interior_desc)] if interior_desc else [],
            kitchen=[DescriptionBlock(category="general", text=kitchen_desc)] if kitchen_desc else [],
            ingredients=[DescriptionBlock(category="general", text=ingredients_desc)] if ingredients_desc else []
        )

def _get_trait_level(trait_value: int) -> str:
    """Convert trait value (0-100) to descriptive level."""
    if trait_value >= 80:
        return "high"
    elif trait_value >= 60:
        return "medium_high"
    elif trait_value >= 40:
        return "medium"
    elif trait_value >= 20:
        return "low_medium"
    else:
        return "low"

def _generate_front_description(
    rng: Random,
    shop: Shop,
    traits: Dict[str, int],
    modifiers: ShopModifiers
) -> str:
    """Generate description of shop front/exterior."""
    themes = modifiers.themes
    cleanliness = traits.get("cleanliness", 50)
    tourist_density = traits.get("tourist_density", 50)
    noise_level = traits.get("noise_level", 50)
    
    cleanliness_level = _get_trait_level(cleanliness)
    tourist_level = _get_trait_level(tourist_density)
    
    # Front appearance based on cleanliness
    front_appearance = {
        "high": ["spotless storefront", "pristine facade", "well-maintained entrance", "neat storefront"],
        "medium_high": ["clean storefront", "tidy entrance", "well-kept facade"],
        "medium": ["simple storefront", "unassuming entrance", "standard facade"],
        "low_medium": ["worn storefront", "humble entrance", "aged facade"],
        "low": ["rustic storefront", "simple entrance", "minimal facade"]
    }[cleanliness_level]
    
    # Tourist/traffic level
    traffic_desc = {
        "high": ["busy street", "popular area", "well-trafficked"],
        "medium_high": ["moderate foot traffic", "accessible location"],
        "medium": ["neighborhood location", "local area"],
        "low_medium": ["quiet street", "off the main path"],
        "low": ["hidden location", "off-beat area", "local secret"]
    }[tourist_level]
    
    # Theme modifiers
    theme_modifier = ""
    if themes:
        if "modern" in themes:
            theme_modifier = "modern storefront with "
        elif "traditional" in themes:
            theme_modifier = "traditional storefront with "
        elif "eco-friendly" in themes:
            theme_modifier = "eco-conscious storefront with "
    
    templates = [
        f"{rng.choice(front_appearance).capitalize()} on a {rng.choice(traffic_desc)}.",
        f"{theme_modifier.capitalize()}{rng.choice(front_appearance)} in a {rng.choice(traffic_desc)} location.",
        f"Shop features a {rng.choice(front_appearance)} with {rng.choice(traffic_desc)}.",
    ]
    
    return rng.choice(templates)

def _generate_interior_description(
    rng: Random,
    shop: Shop,
    traits: Dict[str, int],
    modifiers: ShopModifiers
) -> str:
    """Generate description of shop interior."""
    cleanliness = traits.get("cleanliness", 50)
    seat_comfort = traits.get("seat_comfort", 50)
    noise_level = traits.get("noise_level", 50)
    space = shop.service_style
    
    cleanliness_level = _get_trait_level(cleanliness)
    comfort_level = _get_trait_level(seat_comfort)
    noise_level_desc = _get_trait_level(noise_level)
    
    # Cleanliness descriptions
    clean_desc = {
        "high": ["spotless", "immaculate", "pristine", "gleaming"],
        "medium_high": ["clean", "well-maintained", "tidy"],
        "medium": ["neat", "organized", "standard"],
        "low_medium": ["lived-in", "functional", "humble"],
        "low": ["rustic", "authentic", "no-frills"]
    }[cleanliness_level]
    
    # Seating descriptions
    seating_desc = {
        "high": ["comfortable seating", "spacious seating", "well-appointed seating"],
        "medium_high": ["adequate seating", "decent seating", "standard seating"],
        "medium": ["functional seating", "basic seating", "simple seating"],
        "low_medium": ["compact seating", "minimal seating", "tight seating"],
        "low": ["standing room", "limited seating", "counter-only"]
    }[comfort_level]
    
    # Noise level
    noise_desc = {
        "high": ["lively atmosphere", "bustling interior", "energetic space"],
        "medium_high": ["active atmosphere", "busy interior"],
        "medium": ["moderate activity", "standard atmosphere"],
        "low_medium": ["calm atmosphere", "peaceful interior", "quiet space"],
        "low": ["serene atmosphere", "very quiet", "peaceful environment"]
    }[noise_level_desc]
    
    # Space type
    space_desc = {
        "counter": "counter-service setup",
        "table": "table seating",
        "mixed": "mix of counter and table seating"
    }.get(space, "seating area")
    
    templates = [
        f"{rng.choice(clean_desc).capitalize()} interior with {rng.choice(seating_desc)} and {rng.choice(noise_desc)}.",
        f"The {space_desc} features {rng.choice(clean_desc)} surfaces and {rng.choice(noise_desc)}.",
        f"{rng.choice(clean_desc).capitalize()} space with {rng.choice(seating_desc)}, creating a {rng.choice(noise_desc)}.",
    ]
    
    return rng.choice(templates)

def _generate_kitchen_description(
    rng: Random,
    shop: Shop,
    traits: Dict[str, int],
    modifiers: ShopModifiers
) -> str:
    """Generate description of kitchen/cooking area."""
    cleanliness = traits.get("cleanliness", 50)
    speed_service = traits.get("speed_service", 50)
    specialties = modifiers.specialties
    
    cleanliness_level = _get_trait_level(cleanliness)
    speed_level = _get_trait_level(speed_service)
    
    # Kitchen cleanliness
    kitchen_clean = {
        "high": ["spotless kitchen", "pristine prep area", "immaculate cooking space"],
        "medium_high": ["clean kitchen", "well-maintained prep area"],
        "medium": ["organized kitchen", "standard prep area"],
        "low_medium": ["functional kitchen", "efficient prep area"],
        "low": ["no-frills kitchen", "simple prep area"]
    }[cleanliness_level]
    
    # Speed/efficiency
    efficiency = {
        "high": ["highly efficient", "streamlined", "rapid service"],
        "medium_high": ["efficient", "well-organized", "smooth"],
        "medium": ["standard efficiency", "organized", "routine"],
        "low_medium": ["deliberate pace", "careful preparation"],
        "low": ["methodical approach", "careful cooking"]
    }[speed_level]
    
    # Specialty focus
    specialty_mod = ""
    if specialties:
        if "light broths" in specialties:
            specialty_mod = "focuses on light, clear broths"
        elif "rich broths" in specialties:
            specialty_mod = "specializes in rich, hearty broths"
        elif "quick service" in specialties:
            specialty_mod = "optimized for speed"
        elif "traditional recipes" in specialties:
            specialty_mod = "uses traditional preparation methods"
    
    templates = [
        f"{rng.choice(kitchen_clean).capitalize()} with {rng.choice(efficiency)} workflow. {specialty_mod.capitalize()}." if specialty_mod else f"{rng.choice(kitchen_clean).capitalize()} with {rng.choice(efficiency)} workflow.",
        f"The cooking area is {rng.choice(efficiency)} and maintains {rng.choice(kitchen_clean)}. {specialty_mod.capitalize()}." if specialty_mod else f"The cooking area is {rng.choice(efficiency)} and maintains {rng.choice(kitchen_clean)}.",
        f"{rng.choice(kitchen_clean).capitalize()}, {rng.choice(efficiency)}. {specialty_mod.capitalize()}." if specialty_mod else f"{rng.choice(kitchen_clean).capitalize()}, {rng.choice(efficiency)}.",
    ]
    
    return rng.choice(templates)

def _generate_ingredients_description(
    rng: Random,
    shop: Shop,
    traits: Dict[str, int],
    modifiers: ShopModifiers
) -> str:
    """Generate description of ingredients and sourcing."""
    specialties = modifiers.specialties
    themes = modifiers.themes
    price_band = shop.price_band
    protein_density = traits.get("protein_density", 50)
    oiliness = traits.get("oiliness", 50)
    
    protein_level = _get_trait_level(protein_density)
    oil_level = _get_trait_level(oiliness)
    
    # Price band influences ingredient quality
    quality_desc = {
        "$": ["standard ingredients", "local ingredients", "fresh basics"],
        "$$": ["quality ingredients", "fresh selections", "good quality"],
        "$$$": ["premium ingredients", "high-quality selections", "premium cuts"]
    }.get(price_band, "standard ingredients")
    
    # Protein focus
    protein_focus = {
        "high": ["generous portions", "protein-rich", "substantial servings"],
        "medium_high": ["good portions", "adequate protein", "decent servings"],
        "medium": ["standard portions", "balanced", "moderate servings"],
        "low_medium": ["modest portions", "lighter servings"],
        "low": ["light portions", "minimal protein"]
    }[protein_level]
    
    # Oiliness
    oil_desc = {
        "high": ["richer", "more indulgent"],
        "medium_high": ["moderately rich"],
        "medium": ["balanced"],
        "low_medium": ["lighter", "less oily"],
        "low": ["very light", "minimal oil"]
    }[oil_level]
    
    # Specialty modifiers
    specialty_ingredient = ""
    if specialties:
        if "fresh ingredients" in specialties:
            specialty_ingredient = "sources fresh, local ingredients"
        elif "premium cuts" in specialties:
            specialty_ingredient = "uses premium cuts"
        elif "vegetarian options" in specialties:
            specialty_ingredient = "offers quality vegetarian options"
    
    templates = [
        f"Uses {rng.choice(quality_desc)} with {rng.choice(protein_focus)}. {rng.choice(oil_desc).capitalize()} preparation. {specialty_ingredient.capitalize()}." if specialty_ingredient else f"Uses {rng.choice(quality_desc)} with {rng.choice(protein_focus)}. {rng.choice(oil_desc).capitalize()} preparation.",
        f"{rng.choice(quality_desc).capitalize()} form the base, with {rng.choice(protein_focus)}. {specialty_ingredient.capitalize()}." if specialty_ingredient else f"{rng.choice(quality_desc).capitalize()} form the base, with {rng.choice(protein_focus)}.",
        f"Ingredients are {rng.choice(quality_desc)} and prepared in a {rng.choice(oil_desc)} style. {specialty_ingredient.capitalize()}." if specialty_ingredient else f"Ingredients are {rng.choice(quality_desc)} and prepared in a {rng.choice(oil_desc)} style.",
    ]
    
    return rng.choice(templates)

def enhance_menu_item_description(
    rng: Random,
    base_description: str,
    protein: str,
    noodle: str,
    broth: str,
    shop_traits: Dict[str, int],
    is_unique: bool = False
) -> str:
    """Enhance a menu item description with ingredient details."""
    spice_level = shop_traits.get("spice_heat", 50)
    oiliness = shop_traits.get("oiliness", 50)
    
    spice_desc = {
        "high": ["boldly spiced", "fiery", "intensely spiced"],
        "medium_high": ["well-spiced", "flavorful", "spiced"],
        "medium": ["moderately spiced", "balanced spice"],
        "low_medium": ["mildly spiced", "gentle spice"],
        "low": ["subtly spiced", "mild", "delicate"]
    }[_get_trait_level(spice_level)]
    
    oil_desc = {
        "high": ["rich and indulgent", "full-bodied"],
        "medium_high": ["satisfyingly rich"],
        "medium": ["balanced"],
        "low_medium": ["light and clean"],
        "low": ["very light", "minimal oil"]
    }[_get_trait_level(oiliness)]
    
    # Base description may end with period, strip it and add enhancement
    base_clean = base_description.rstrip('. ')
    
    if is_unique:
        enhancement_prefix = f"{rng.choice(['House specialty', 'Signature preparation', 'Unique take'])} - "
    else:
        enhancement_prefix = ""
    
    templates = [
        f"{base_clean}. {enhancement_prefix}{rng.choice(spice_desc).capitalize()} with {rng.choice(oil_desc)} broth.",
        f"{base_clean}. {enhancement_prefix}Features {rng.choice(spice_desc)} seasoning and {rng.choice(oil_desc)} preparation.",
        f"{base_clean}. {enhancement_prefix}{rng.choice(spice_desc).capitalize()} and {rng.choice(oil_desc)}.",
    ]
    
    return rng.choice(templates)
