from __future__ import annotations
from typing import Dict, Tuple
from src.schema.models import Persona, Shop

def range_fit(value: int, target: Tuple[int, int]) -> float:
    lo, hi = target
    if value < lo:
        return max(0.0, 1.0 - (lo - value) / max(lo, 1))
    if value > hi:
        return max(0.0, 1.0 - (value - hi) / max(100 - hi, 1))
    return 1.0

def score_shop_for_persona(persona: Persona, shop: Shop) -> float:
    # 0..100 normalized score
    total = 0.0
    denom = 0.0
    for trait_id, w in persona.weights.items():
        est = shop.traits.get(trait_id)
        if not est or est.value is None:
            continue
        fit = range_fit(est.value, persona.targets.get(trait_id, (0, 100)))
        total += w * fit * est.confidence
        denom += abs(w)
    if denom == 0:
        return 50.0
    # scale to 0..100 with a sigmoid-ish clamp
    raw = total / denom
    # raw is roughly -1..+1
    scaled = (raw + 1) * 50
    return max(0.0, min(100.0, scaled))
