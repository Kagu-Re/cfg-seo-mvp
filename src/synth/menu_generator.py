from __future__ import annotations
from typing import Dict, List, Set, Tuple, Any, Optional
from random import Random
from src.schema.models import MenuItem, ShopModifiers, IngredientPortion
from dataclasses import dataclass
from src.synth.nutrition_calculator import (
    calculate_ingredient_portions,
    calculate_ingredients_netto,
    calculate_dish_brutto,
    calculate_nutrition,
    calculate_ingredient_cost,
    calculate_dish_price
)

@dataclass
class Taxonomy:
    proteins: Dict[str, Dict]
    noodles: Dict[str, Dict]
    broths: Dict[str, Dict]
    shop_modifiers: Dict[str, Dict]
    menu_structure: Dict[str, int] = None
    menu_archetypes: Dict[str, Dict] = None  # archetype_id -> archetype data
    uniqueness: Dict[str, any] = None

def load_taxonomy(config: Dict) -> Taxonomy:
    """Load taxonomy from config."""
    # Load menu archetypes if present
    menu_archetypes_dict = {}
    if "menu_archetypes" in config:
        for archetype in config["menu_archetypes"]:
            menu_archetypes_dict[archetype["id"]] = archetype
    
    return Taxonomy(
        proteins={p["id"]: p for p in config["proteins"]["categories"]},
        noodles={n["id"]: n for n in config["noodles"]["categories"]},
        broths={b["id"]: b for b in config["broths"]["base_types"]},
        shop_modifiers=config["shop_modifiers"]["name_patterns"],
        menu_structure=config.get("menu_structure", {}),
        menu_archetypes=menu_archetypes_dict,
        uniqueness=config.get("uniqueness", {})
    )

def extract_name_theme(shop_name: str, patterns: Optional[Dict[str, Dict]] = None) -> str:
    """
    Extract theme from shop name deterministically (e.g., 'Bamboo Cart #9' -> 'Bamboo').
    
    Args:
        shop_name: Shop name to extract theme from
        patterns: Dict of pattern names to pattern data (from taxonomy.shop_modifiers)
    
    Returns:
        Pattern name (e.g., "Bamboo") or "Bamboo" as default fallback
    """
    # Tokenize shop name (split by space, remove '#', numbers, etc.)
    tokens = shop_name.split()
    cleaned_tokens = [t.strip('#').rstrip('0123456789').strip() for t in tokens]
    
    # If patterns dict provided, use it for matching
    if patterns:
        # Match tokens against pattern keys (sorted for determinism)
        pattern_keys = sorted(patterns.keys())
        for token in cleaned_tokens:
            for pattern_key in pattern_keys:
                if pattern_key.lower() in token.lower() or token.lower() in pattern_key.lower():
                    return pattern_key
    
    # Fallback: hardcoded pattern list (for backward compatibility)
    fallback_patterns = ["Bamboo", "Neon", "River", "Golden", "Swift", 
                         "Lantern", "Copper", "Misty", "Quiet", "Hidden",
                         "Cart", "Temple", "Dock"]
    for theme in fallback_patterns:
        for token in cleaned_tokens:
            if theme.lower() in token.lower():
                return theme
    
    return "Bamboo"  # default fallback

def _generate_common_description(
    rng: Random,
    protein: str,
    noodle: str,
    broth: str
) -> str:
    """Generate common description template."""
    templates = [
        f"Classic {protein.replace('_', ' ')} {noodle.replace('_', ' ')} soup in {broth.replace('_', ' ')} broth.",
        f"Traditional {noodle.replace('_', ' ')} with {protein.replace('_', ' ')} in rich {broth.replace('_', ' ')}.",
        f"{broth.replace('_', ' ').title()} {noodle.replace('_', ' ')} soup topped with {protein.replace('_', ' ')}.",
        f"Signature {protein.replace('_', ' ')} {noodle.replace('_', ' ')} in {broth.replace('_', ' ')} broth.",
    ]
    return rng.choice(templates)

def _generate_unique_description(
    rng: Random,
    protein: str,
    noodle: str,
    broth: str,
    modifiers: ShopModifiers,
    theme_data: Dict
) -> str:
    """Generate unique description based on shop theme."""
    theme_words = theme_data.get("themes", [])
    specialty = rng.choice(theme_data.get("specialties", ["special"])) if theme_data.get("specialties") else "special"
    
    protein_label = protein.replace("_", " ")
    noodle_label = noodle.replace("_", " ")
    broth_label = broth.replace("_", " ")
    
    templates = [
        f"{specialty.capitalize()} {protein_label} {noodle_label} with {broth_label} - {', '.join(theme_words[:2])}.",
        f"House specialty: {protein_label} {noodle_label} in {broth_label}, featuring {specialty}.",
        f"Unique {noodle_label} preparation with {protein_label} and {broth_label}, {theme_words[0] if theme_words else 'distinctive'} style.",
        f"{theme_words[0].capitalize() if theme_words else 'Special'} {protein_label} {noodle_label} in {broth_label} broth.",
    ]
    return rng.choice(templates)

def _is_too_similar(description: str, existing: List[MenuItem], threshold: float = 0.85) -> bool:
    """Check if description is too similar to existing items."""
    from src.quality.dedupe import jaccard
    
    desc_words = set(description.lower().split())
    for item in existing:
        item_words = set(item.description.lower().split())
        similarity = jaccard(desc_words, item_words)
        if similarity > threshold:
            return True
    return False

def _vary_description(rng: Random, description: str) -> str:
    """Vary a description to reduce similarity."""
    # Add variation words
    variations = ["distinctive", "special", "house-made", "artisan", "handcrafted"]
    if rng.random() < 0.5:
        return f"{rng.choice(variations).capitalize()} {description.lower()}"
    return description

def _select_for_theme(
    rng: Random,
    options: List[str],
    theme_data: Dict,
    taxonomy: Taxonomy
) -> str:
    """Select ingredient that fits shop theme."""
    specialties = theme_data.get("specialties", [])
    specialties_str = str(specialties).lower()
    if "vegetarian" in specialties_str or "light" in specialties_str:
        # Prefer vegetarian/light options
        veg_options = [o for o in options if o in ["vegetarian", "vegan"]]
        if veg_options:
            return rng.choice(veg_options)
    return rng.choice(options)

def _generate_item_name(rng: Random, protein: str, noodle: str) -> str:
    """Generate common item name."""
    protein_label = protein.replace("_", " ").title()
    noodle_label = noodle.replace("_", " ").title()
    return f"{protein_label} {noodle_label} Soup"

def _generate_unique_item_name(
    rng: Random,
    protein: str,
    noodle: str,
    theme: str
) -> str:
    """Generate unique item name with theme."""
    protein_label = protein.replace("_", " ").title()
    noodle_label = noodle.replace("_", " ").title()
    theme_modifiers = {
        "Bamboo": "Bamboo",
        "Golden": "Golden",
        "River": "Riverside",
        "Neon": "Neon",
        "Swift": "Swift",
        "Lantern": "Lantern",
        "Copper": "Copper",
        "Misty": "Misty",
        "Quiet": "Quiet",
        "Hidden": "Hidden",
    }
    modifier = theme_modifiers.get(theme, "Special")
    return f"{modifier} {protein_label} {noodle_label}"

def _breakdown_category_to_ingredients(
    rng: Random,
    category_id: str,
    category_data: Dict,
    total_weight_g: float,
    category_type: str  # "protein", "noodle", "broth"
) -> List[IngredientPortion]:
    """
    Break down a category weight into individual ingredient portions.
    Returns a list of IngredientPortion objects.
    """
    ingredients = []
    
    if category_type == "broth":
        # Broths are usually single ingredients, just use the label
        label = category_data.get("label", category_id.replace("_", " ").title())
        ingredients.append(IngredientPortion(
            ingredient_id=category_id,
            label=label,
            role="broth",
            weight_g=total_weight_g
        ))
    else:
        # For proteins and noodles, use variants from taxonomy
        variants = category_data.get("variants", [])
        
        if not variants:
            # Fallback to label if no variants
            label = category_data.get("label", category_id.replace("_", " ").title())
            ingredients.append(IngredientPortion(
                ingredient_id=category_id,
                label=label,
                role=category_type,
                weight_g=total_weight_g
            ))
        else:
            # Select 1-3 variants (deterministic based on rng state)
            num_variants = rng.randint(1, min(3, len(variants)))
            selected_variants = rng.sample(variants, num_variants)
            
            # Distribute weight across selected variants
            if len(selected_variants) == 1:
                # Single variant gets all weight
                ingredients.append(IngredientPortion(
                    ingredient_id=f"{category_id}_{selected_variants[0].replace(' ', '_').lower()}",
                    label=selected_variants[0],
                    role=category_type,
                    weight_g=total_weight_g
                ))
            else:
                # Multiple variants: distribute weights (60/40 or 50/30/20)
                weights = []
                if len(selected_variants) == 2:
                    weights = [0.6, 0.4]
                else:  # 3 variants
                    weights = [0.5, 0.3, 0.2]
                
                for i, variant in enumerate(selected_variants):
                    weight_g = total_weight_g * weights[i]
                    ingredients.append(IngredientPortion(
                        ingredient_id=f"{category_id}_{variant.replace(' ', '_').lower()}",
                        label=variant,
                        role=category_type,
                        weight_g=weight_g
                    ))
    
    return ingredients

def generate_common_menu_items(
    rng: Random,
    taxonomy: Taxonomy,
    count: int,
    price_band: str,
    shop_traits: Dict[str, int] = None,
    nutrition_config: Optional[Dict] = None
) -> List[MenuItem]:
    """Generate 80% common menu items."""
    items = []
    common_proteins = [p for p, data in taxonomy.proteins.items() if data.get("common", True)]
    common_noodles = [n for n, data in taxonomy.noodles.items() if data.get("common", True)]
    common_broths = [b for b, data in taxonomy.broths.items() if data.get("common", True)]
    
    if not common_proteins or not common_noodles or not common_broths:
        # Fallback to all if no common items
        common_proteins = list(taxonomy.proteins.keys())
        common_noodles = list(taxonomy.noodles.keys())
        common_broths = list(taxonomy.broths.keys())
    
    # Get protein density trait (default 50 if not available)
    protein_density = shop_traits.get("protein_density", 50) if shop_traits else 50
    
    for i in range(count):
        protein = rng.choice(common_proteins)
        noodle = rng.choice(common_noodles)
        broth = rng.choice(common_broths)
        
        # Generate description from common templates
        description = _generate_common_description(rng, protein, noodle, broth)
        
        # Enhance with trait-based details if traits available
        if shop_traits:
            from src.synth.descriptions import enhance_menu_item_description
            description = enhance_menu_item_description(
                rng, description, protein, noodle, broth, shop_traits, is_unique=False
            )
        
        # Generate ingredient portions (simplified - no weights if nutrition_config not available)
        ingredient_weights = []
        nutrition = None
        
        # Note: For MVP, we can generate simple ingredient lists without precise weights
        # If nutrition_config is needed later, it can be added back optionally
        protein_data = taxonomy.proteins.get(protein, {})
        noodle_data = taxonomy.noodles.get(noodle, {})
        broth_data = taxonomy.broths.get(broth, {})
        
        # Create simple ingredient portions (no weights for MVP)
        protein_label = protein_data.get("label", protein.replace("_", " ").title())
        noodle_label = noodle_data.get("label", noodle.replace("_", " ").title())
        broth_label = broth_data.get("label", broth.replace("_", " ").title())
        
        ingredient_weights.append(IngredientPortion(ingredient_id=protein, label=protein_label, role="protein", weight_g=0.0))
        ingredient_weights.append(IngredientPortion(ingredient_id=noodle, label=noodle_label, role="noodle", weight_g=0.0))
        ingredient_weights.append(IngredientPortion(ingredient_id=broth, label=broth_label, role="broth", weight_g=0.0))
        
        items.append(MenuItem(
            id=f"common-{i+1}",
            name=_generate_item_name(rng, protein, noodle),
            description=description,
            protein=protein,
            noodle=noodle,
            broth=broth,
            price_range=price_band,
            is_unique=False,
            spice_level=rng.randint(20, 80),
            ingredient_weights=ingredient_weights,
            nutrition=nutrition
        ))
    
    return items

def generate_unique_menu_items(
    rng: Random,
    taxonomy: Taxonomy,
    shop_name: str,
    shop_modifiers: ShopModifiers,
    count: int,
    price_band: str,
    existing_items: List[MenuItem],
    shop_traits: Dict[str, int] = None,
    nutrition_config: Optional[Dict] = None
) -> List[MenuItem]:
    """Generate 20% unique menu items based on shop theme."""
    items = []
    theme = extract_name_theme(shop_name)
    theme_data = taxonomy.shop_modifiers.get(theme, {})
    
    # Use all proteins/noodles for uniqueness (can include less common ones)
    all_proteins = list(taxonomy.proteins.keys())
    all_noodles = list(taxonomy.noodles.keys())
    all_broths = list(taxonomy.broths.keys())
    
    for i in range(count):
        # Bias toward shop specialties
        if theme_data.get("specialties"):
            # Use specialty-appropriate ingredients
            protein = _select_for_theme(rng, all_proteins, theme_data, taxonomy)
            noodle = _select_for_theme(rng, all_noodles, theme_data, taxonomy)
            broth = _select_for_theme(rng, all_broths, theme_data, taxonomy)
        else:
            protein = rng.choice(all_proteins)
            noodle = rng.choice(all_noodles)
            broth = rng.choice(all_broths)
        
        # Generate unique description
        description = _generate_unique_description(
            rng, protein, noodle, broth, shop_modifiers, theme_data
        )
        
        # Enhance with trait-based details if traits available
        if shop_traits:
            from src.synth.descriptions import enhance_menu_item_description
            description = enhance_menu_item_description(
                rng, description, protein, noodle, broth, shop_traits, is_unique=True
            )
        
        # Ensure uniqueness by checking similarity
        if _is_too_similar(description, existing_items):
            description = _vary_description(rng, description)
        
        # Generate ingredient portions (simplified - no weights for MVP)
        ingredient_weights = []
        nutrition = None
        
        protein_data = taxonomy.proteins.get(protein, {})
        noodle_data = taxonomy.noodles.get(noodle, {})
        broth_data = taxonomy.broths.get(broth, {})
        
        # Create simple ingredient portions (no weights for MVP)
        protein_label = protein_data.get("label", protein.replace("_", " ").title())
        noodle_label = noodle_data.get("label", noodle.replace("_", " ").title())
        broth_label = broth_data.get("label", broth.replace("_", " ").title())
        
        ingredient_weights.append(IngredientPortion(ingredient_id=protein, label=protein_label, role="protein", weight_g=0.0))
        ingredient_weights.append(IngredientPortion(ingredient_id=noodle, label=noodle_label, role="noodle", weight_g=0.0))
        ingredient_weights.append(IngredientPortion(ingredient_id=broth, label=broth_label, role="broth", weight_g=0.0))
        
        items.append(MenuItem(
            id=f"unique-{i+1}",
            name=_generate_unique_item_name(rng, protein, noodle, theme),
            description=description,
            protein=protein,
            noodle=noodle,
            broth=broth,
            price_range=price_band,
            is_unique=True,
            spice_level=rng.randint(10, 100),
            custom_modifiers=theme_data.get("themes", [])[:2],
            ingredient_weights=ingredient_weights,
            nutrition=nutrition
        ))
    
    return items

def generate_shop_menu(
    rng: Random,
    taxonomy: Taxonomy,
    shop_name: str,
    price_band: str,
    shop_modifiers: ShopModifiers,
    shop_traits: Dict[str, int] = None,
    nutrition_config: Optional[Dict] = None
) -> Tuple[List[MenuItem], str]:
    """Generate complete menu (80% common, 20% unique)."""
    menu_config = taxonomy.menu_structure or {
        "common_items": 8,
        "unique_items": 2
    }
    
    common_count = menu_config.get("common_items", 8)
    unique_count = menu_config.get("unique_items", 2)
    
    common_items = generate_common_menu_items(
        rng, taxonomy, common_count, price_band, 
        shop_traits if shop_traits else {}, nutrition_config
    )
    unique_items = generate_unique_menu_items(
        rng, taxonomy, shop_name, shop_modifiers, unique_count, price_band, 
        common_items, shop_traits if shop_traits else {}, nutrition_config
    )
    
    all_items = common_items + unique_items
    signature = unique_items[0].name if unique_items else common_items[0].name if common_items else None
    
    return all_items, signature
