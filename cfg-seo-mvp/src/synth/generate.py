from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from random import Random
from src.schema.models import Shop, TraitEstimate

ADJ = ["Golden", "Quiet", "Swift", "Lantern", "River", "Bamboo", "Neon", "Hidden", "Copper", "Misty"]
NOUN = ["Bowl", "Noodle", "Broth", "Kitchen", "Corner", "Stand", "House", "Lab", "Cart", "Workshop"]

def _mk_name(rng: Random) -> str:
    return f"{rng.choice(ADJ)} {rng.choice(NOUN)}"

def _rand_hours(rng: Random) -> Optional[Dict[str, str]]:
    if rng.random() < 0.15:
        return None
    open_h = rng.choice(["07:00","08:00","09:00","10:00","11:00"])
    close_h = rng.choice(["15:00","16:00","18:00","20:00","22:00","23:30"])
    return {"open": open_h, "close": close_h}

def _truth_traits(rng: Random) -> Dict[str, int]:
    # produce varied traits, not all medium
    def clamp(x): return max(0, min(100, int(x)))
    base = {
        "speed_service": rng.randint(20, 95),
        "wait_time": rng.randint(0, 90),
        "ease_ordering": rng.randint(20, 95),
        "price_value": rng.randint(20, 95),
        "noise_level": rng.randint(5, 95),
        "seat_comfort": rng.randint(10, 95),
        "cleanliness": rng.randint(20, 95),
        "english_support": rng.randint(0, 90),
        "tourist_density": rng.randint(0, 95),
        "protein_density": rng.randint(10, 95),
        "oiliness": rng.randint(0, 95),
        "spice_heat": rng.randint(0, 100),
        "digestive_safety": rng.randint(10, 95),
        "pet_tolerance": rng.randint(0, 80),
        "late_night": rng.randint(0, 100),
        "payment_cashless": rng.randint(0, 100),
    }
    return {k: clamp(v) for k, v in base.items()}

def _fuzzy_init_from_truth(rng: Random, truth: Dict[str, int]) -> Dict[str, TraitEstimate]:
    traits: Dict[str, TraitEstimate] = {}
    for k, v in truth.items():
        if rng.random() < rng.uniform(0.2, 0.4):
            traits[k] = TraitEstimate(value=None, confidence=0.0, evidence_count=0)
            continue
        noisy = v + rng.randint(-20, 20)
        conf = rng.uniform(0.1, 0.6)
        traits[k] = TraitEstimate(value=max(0, min(100, noisy)), confidence=conf, evidence_count=rng.randint(0, 2))
    return traits

def generate_shops(city: str, areas: List[str], n: int, seed: int) -> List[Shop]:
    rng = Random(seed)
    shops: List[Shop] = []
    for i in range(1, n + 1):
        place_id = f"NS-{i:04d}"
        area = rng.choice(areas)
        payment = ["cash"]
        if rng.random() < 0.65:
            payment.append("qr")
        if rng.random() < 0.35:
            payment.append("card")
        truth = _truth_traits(rng)
        # correlate cashless with payment options a bit
        if "qr" in payment or "card" in payment:
            truth["payment_cashless"] = max(truth["payment_cashless"], rng.randint(50, 95))
        else:
            truth["payment_cashless"] = min(truth["payment_cashless"], rng.randint(0, 35))

        open_hours = _rand_hours(rng)
        if open_hours and open_hours.get("close", "00:00") >= "21:00":
            truth["late_night"] = max(truth["late_night"], rng.randint(60, 100))

        shop = Shop(
            place_id=place_id,
            name=_mk_name(rng) + f" #{rng.randint(1, 9)}",
            city=city,
            area=area,
            price_band=rng.choice(["$","$$","$$$"]),
            service_style=rng.choice(["counter","table","mixed"]),
            payment=payment,
            open_hours=open_hours,
            truth_traits=truth,
            traits=_fuzzy_init_from_truth(rng, truth),
            truth_notes=rng.choice([
                "Bright broth, fast turnover, clean counter.",
                "Calm at late morning, gets busy at lunch.",
                "Street energy, bold spice, locals drifting in.",
                "Comfort seating, steady pace, predictable bowl.",
            ])
        )
        shops.append(shop)
    return shops
