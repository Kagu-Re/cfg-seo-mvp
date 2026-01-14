from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Set
from random import Random
from src.schema.models import Shop, TraitEstimate, ShopModifiers
from src.synth.menu_generator import load_taxonomy, generate_shop_menu, extract_name_theme
from src.synth.descriptions import generate_shop_descriptions
from src.config.loader import load_yaml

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

def _generate_unique_notes(rng: Random, shop_name: str, modifiers: ShopModifiers) -> str:
    """Generate unique truth notes based on shop theme."""
    themes = modifiers.themes
    specialties = modifiers.specialties
    
    if themes and specialties:
        theme_str = ", ".join(themes[:2])
        specialty_str = specialties[0] if specialties else "quality"
        return f"{theme_str.capitalize()} atmosphere. Known for {specialty_str}."
    
    return rng.choice([
        "Bright broth, fast turnover, clean counter.",
        "Calm at late morning, gets busy at lunch.",
        "Street energy, bold spice, locals drifting in.",
        "Comfort seating, steady pace, predictable bowl.",
    ])

def generate_shops(
    city: str, 
    areas: List[str], 
    n: int, 
    seed: int,
    phrase_templates: Optional[Dict[str, Any]] = None,
    sentence_patterns: Optional[Dict[str, Any]] = None
) -> List[Shop]:
    rng = Random(seed)
    
    # Load taxonomy
    taxonomy = None
    description_taxonomy = None
    try:
        taxonomy_config = load_yaml("configs/taxonomy.yaml")
        taxonomy = load_taxonomy(taxonomy_config)
        description_taxonomy = taxonomy_config.get("shop_descriptions", {})
    except Exception:
        # Fallback if taxonomy doesn't exist yet
        taxonomy = None
    
    # Load nutrition/pricing config
    nutrition_config = None
    try:
        nutrition_config = load_yaml("configs/ingredient_costs.yaml")
    except Exception:
        # Fallback if config doesn't exist yet
        nutrition_config = None
    
    shops: List[Shop] = []
    used_descriptions: Set[str] = set()  # Track for uniqueness
    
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

        shop_name = _mk_name(rng) + f" #{rng.randint(1, 9)}"
        price_band = rng.choice(["$","$$","$$$"])
        service_style = rng.choice(["counter","table","mixed"])
        
        # Generate shop modifiers and menu if taxonomy available
        menu = []
        signature_dish = None
        modifiers = ShopModifiers()
        descriptions = {}
        
        if taxonomy:
            # Generate shop modifiers based on name
            theme = extract_name_theme(shop_name)
            theme_data = taxonomy.shop_modifiers.get(theme, {})
            modifiers = ShopModifiers(
                themes=theme_data.get("themes", []),
                specialties=theme_data.get("specialties", []),
                signature_modifiers=theme_data.get("signature_modifiers", []),
                unique_traits={}
            )
            
            # Generate menu (with traits for enhanced descriptions)
            menu, signature_dish = generate_shop_menu(
                rng, taxonomy, shop_name, price_band, modifiers, truth, nutrition_config,
                phrase_templates=phrase_templates, sentence_patterns=sentence_patterns
            )
        
        # Create temporary shop for description generation
        from src.schema.models import ShopDescriptions
        temp_shop = Shop(
            place_id=place_id,
            name=shop_name,
            city=city,
            area=area,
            price_band=price_band,
            service_style=service_style,
            payment=payment,
            open_hours=open_hours,
            truth_traits=truth,
            traits=_fuzzy_init_from_truth(rng, truth),
            truth_notes="",
            menu=[],
            modifiers=modifiers,
            signature_dish=None,
            descriptions=ShopDescriptions()
        )
        
        # Generate detailed descriptions (persona will be passed later when rendering per-persona pages)
        descriptions = generate_shop_descriptions(
            rng, temp_shop, modifiers, description_taxonomy,
            sentence_patterns=sentence_patterns, persona=None
        )

        shop = Shop(
            place_id=place_id,
            name=shop_name,
            city=city,
            area=area,
            price_band=price_band,
            service_style=service_style,
            payment=payment,
            open_hours=open_hours,
            truth_traits=truth,
            traits=_fuzzy_init_from_truth(rng, truth),
            truth_notes=_generate_unique_notes(rng, shop_name, modifiers),
            menu=menu,
            modifiers=modifiers,
            signature_dish=signature_dish,
            descriptions=descriptions
        )
        shops.append(shop)
    return shops
