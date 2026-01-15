from __future__ import annotations
from typing import Dict, Any, List, Optional
from src.schema.models import Shop, TraitDef, Persona
from src.scoring.score import score_shop_for_persona
from src.render.shop_highlights import generate_shop_highlights

def confidence_label(conf: float, labels: Dict[str, float]) -> str:
    if conf >= labels.get("verified_min", 0.75):
        return "Verified"
    if conf >= labels.get("likely_min", 0.45):
        return "Likely"
    return "Unverified"

def build_shop_view(
    shop: Shop, 
    persona: Persona, 
    trait_defs: Dict[str, TraitDef],
    keyword: Optional[str] = None,
    use_ai: bool = False
) -> Dict[str, Any]:
    """
    Build shop view model for templates.
    
    Args:
        shop: Shop object
        persona: Persona object
        trait_defs: Trait definitions dictionary
        keyword: Primary keyword for the page (optional, for AI enhancement)
        use_ai: Whether to use AI-enhanced descriptions (default: False)
    """
    score = score_shop_for_persona(persona, shop)
    chips = []
    # show a small set of traits that matter to the persona
    for trait_id in list(persona.weights.keys())[:5]:
        est = shop.traits.get(trait_id)
        if not est or est.value is None:
            continue
        td = trait_defs[trait_id]
        chips.append({"id": trait_id, "label": td.label, "value": est.value, "confidence": est.confidence})
    
    # Generate persona-toned shop highlights (with optional AI enhancement)
    highlights = generate_shop_highlights(shop, persona)
    if use_ai and keyword:
        try:
            from src.ai.description_enhancer import enhance_shop_highlights_ai
            ai_highlights = enhance_shop_highlights_ai(shop, persona, keyword, fallback_highlights=highlights)
            if ai_highlights:
                highlights = ai_highlights
        except Exception:
            # Fall back to template highlights on error
            pass
    
    # Convert menu items to dicts for template compatibility
    menu_items = []
    if shop.menu:
        from src.schema.models import MenuItem
        for menu_item in shop.menu:
            if menu_item is None:
                # Skip None items
                continue
            if isinstance(menu_item, MenuItem):
                menu_items.append(menu_item.model_dump())
            elif isinstance(menu_item, dict):
                # Ensure is_unique exists
                menu_dict = menu_item.copy()
                if "is_unique" not in menu_dict:
                    menu_dict["is_unique"] = False
                menu_items.append(menu_dict)
            else:
                # Fallback
                menu_items.append({"name": str(menu_item), "is_unique": False})
    
    # Convert descriptions to dict format for template compatibility
    descriptions_dict = None
    if shop.descriptions:
        from src.schema.models import ShopDescriptions
        if isinstance(shop.descriptions, ShopDescriptions):
            descriptions_dict = {
                "front": [{"text": comp.text, "confidence": comp.confidence} for comp in shop.descriptions.front] if shop.descriptions.front else [],
                "interior": [{"text": comp.text, "confidence": comp.confidence} for comp in shop.descriptions.interior] if shop.descriptions.interior else [],
                "kitchen": [{"text": comp.text, "confidence": comp.confidence} for comp in shop.descriptions.kitchen] if shop.descriptions.kitchen else [],
                "ingredients": [{"text": comp.text, "confidence": comp.confidence} for comp in shop.descriptions.ingredients] if shop.descriptions.ingredients else [],
            }
        elif isinstance(shop.descriptions, dict):
            descriptions_dict = shop.descriptions
    
    return {
        "place_id": shop.place_id,
        "name": shop.name,
        "area": shop.area,
        "price_band": shop.price_band,
        "persona_score": score,
        "chips": chips,
        "verdict": f"Best match score {score:.0f}/100 for {persona.title}.",
        "highlights": highlights,
        "last_verified_at": "2026-01-12",
        "menu": menu_items if menu_items else None,
        "signature_dish": shop.signature_dish,
        "descriptions": descriptions_dict,
    }
