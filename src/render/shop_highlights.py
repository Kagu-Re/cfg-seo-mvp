"""
Generate persona-toned shop highlights based on shop profile and details.
Replaces generic order scripts and watch-outs with personalized content.
"""
from __future__ import annotations
from typing import List
from src.schema.models import Shop, Persona


def generate_shop_highlights(shop: Shop, persona: Persona) -> List[str]:
    """
    Generate 2-3 highlight sentences about the shop, written in persona tone,
    based on shop profile, details, and persona matching.
    Uses shop descriptions and characteristics to ensure uniqueness.
    
    Returns a list of highlight strings (2-3 items).
    """
    highlights = []
    
    # Extract key info from shop descriptions (front/interior/kitch/ingredients)
    description_snippets = []
    if shop.descriptions:
        # Get first component from each description section
        if shop.descriptions.front and len(shop.descriptions.front) > 0:
            desc_text = shop.descriptions.front[0].text if hasattr(shop.descriptions.front[0], 'text') else str(shop.descriptions.front[0])
            description_snippets.append(desc_text)
        if shop.descriptions.interior and len(shop.descriptions.interior) > 0:
            desc_text = shop.descriptions.interior[0].text if hasattr(shop.descriptions.interior[0], 'text') else str(shop.descriptions.interior[0])
            description_snippets.append(desc_text)
        if shop.descriptions.kitchen and len(shop.descriptions.kitchen) > 0:
            desc_text = shop.descriptions.kitchen[0].text if hasattr(shop.descriptions.kitchen[0], 'text') else str(shop.descriptions.kitchen[0])
            description_snippets.append(desc_text)
    
    # 1. Signature dish + persona tone
    if shop.signature_dish:
        if persona.id == "budget_survival":
            highlights.append(f"Signature {shop.signature_dish} offers solid value.")
        elif persona.id == "athlete_recovery":
            highlights.append(f"The {shop.signature_dish} is a protein-forward option here.")
        elif persona.id == "nomad_focus":
            highlights.append(f"Quick pick: {shop.signature_dish} for reliable service.")
        elif persona.id == "local_explorer":
            highlights.append(f"Local favorite: {shop.signature_dish} showcases authentic flavors.")
        else:
            highlights.append(f"Known for {shop.signature_dish}.")
    
    # 2. Location + service style (persona-toned)
    location_desc = f"{shop.area} location"
    if shop.service_style == "counter":
        if persona.id == "budget_survival":
            location_desc += " with fast counter service"
        elif persona.id == "nomad_focus":
            location_desc += " — counter service for quick ordering"
        else:
            location_desc += " (counter service)"
    elif shop.service_style == "table":
        if persona.id == "athlete_recovery":
            location_desc += " with table service for comfortable dining"
        elif persona.id == "nomad_focus":
            location_desc += " — table service available"
        else:
            location_desc += " (table service)"
    
    highlights.append(location_desc + ".")
    
    # 3. Price + value (especially for budget persona)
    if persona.id == "budget_survival":
        if shop.price_band == "$":
            highlights.append(f"{shop.price_band} pricing delivers excellent value.")
        elif shop.price_band == "$$":
            highlights.append(f"{shop.price_band} price point with generous portions.")
    elif persona.id == "nomad_focus" and shop.price_band in ["$", "$$"]:
        highlights.append(f"{shop.price_band} pricing — predictable and straightforward.")
    
    # 4. Extract unique detail from shop descriptions (if available)
    if description_snippets and len(description_snippets) > 0:
        # Use first snippet, adapt to persona tone
        snippet = description_snippets[0].lower().rstrip('.')
        if persona.id == "budget_survival":
            highlights.append(f"{snippet.capitalize()} — keeps costs reasonable.")
        elif persona.id == "nomad_focus":
            highlights.append(f"{snippet.capitalize()} — low-friction setup.")
        elif persona.id == "athlete_recovery":
            highlights.append(f"{snippet.capitalize()} — maintains quality standards.")
        elif persona.id == "local_explorer":
            highlights.append(f"{snippet.capitalize()} — authentic local character.")
    
    # 5. Trait-based highlights (persona-relevant, only if not already covered)
    if len(highlights) < 3 and shop.traits:
        if persona.id == "nomad_focus":
            noise_est = shop.traits.get("noise_level")
            if noise_est and noise_est.value is not None and noise_est.value < 40:
                highlights.append("Quiet atmosphere suitable for focused work.")
        
        elif persona.id == "athlete_recovery":
            protein_est = shop.traits.get("protein_density")
            if protein_est and protein_est.value is not None and protein_est.value > 60:
                highlights.append("High protein density in menu options.")
        
        elif persona.id == "budget_survival":
            value_est = shop.traits.get("price_value")
            if value_est and value_est.value is not None and value_est.value > 70:
                highlights.append("Strong value-to-portion ratio.")
    
    # Fallback if we have fewer than 2 highlights
    if len(highlights) < 2:
        if persona.id == "budget_survival":
            highlights.append(f"Worth checking out for budget-conscious diners.")
        elif persona.id == "nomad_focus":
            highlights.append(f"Good option for predictable, efficient service.")
        elif persona.id == "athlete_recovery":
            highlights.append(f"Suitable for post-workout nutrition needs.")
        elif persona.id == "local_explorer":
            highlights.append(f"Offers authentic local dining experience.")
    
    # Limit to 2-3 highlights to avoid duplication
    return highlights[:3]
