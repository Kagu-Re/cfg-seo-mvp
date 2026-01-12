from __future__ import annotations
from typing import Dict, Any, List
from src.schema.models import Shop, TraitDef, Persona
from src.scoring.score import score_shop_for_persona

def confidence_label(conf: float, labels: Dict[str, float]) -> str:
    if conf >= labels.get("verified_min", 0.75):
        return "Verified"
    if conf >= labels.get("likely_min", 0.45):
        return "Likely"
    return "Unverified"

def build_shop_view(shop: Shop, persona: Persona, trait_defs: Dict[str, TraitDef]) -> Dict[str, Any]:
    score = score_shop_for_persona(persona, shop)
    chips = []
    # show a small set of traits that matter to the persona
    for trait_id in list(persona.weights.keys())[:5]:
        est = shop.traits.get(trait_id)
        if not est or est.value is None:
            continue
        td = trait_defs[trait_id]
        chips.append({"id": trait_id, "label": td.label, "value": est.value, "confidence": est.confidence})
    return {
        "place_id": shop.place_id,
        "name": shop.name,
        "area": shop.area,
        "price_band": shop.price_band,
        "persona_score": score,
        "chips": chips,
        "verdict": f"Best match score {score:.0f}/100 for {persona.title}.",
        "order_script": "Please recommend your signature noodle soup. Not too spicy, please.",
        "watch_outs": ["Lunch rush may increase wait time.", "Payment options vary; check at counter."],
        "last_verified_at": "2026-01-12",
    }
