from __future__ import annotations
from typing import Dict, List, Set, Tuple, Any, Optional
from pathlib import Path
from random import Random
from src.schema.models import MenuItem, ShopModifiers, IngredientPortion, ALLOWED_VARIATIONS
from dataclasses import dataclass
from src.synth.archetype_selector import select_archetype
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

def _match_name_patterns(shop_name: str, patterns: Dict[str, Dict]) -> str:
    """
    Helper function to match shop name against pattern keys deterministically.
    
    Args:
        shop_name: Shop name to extract theme from
        patterns: Dict of pattern names to pattern data (from taxonomy.shop_modifiers)
    
    Returns:
        Pattern name (e.g., "Bamboo") or empty string if no match
    """
    # Tokenize shop name (split by space, remove '#', numbers, etc.)
    tokens = shop_name.split()
    cleaned_tokens = [t.strip('#').rstrip('0123456789').strip() for t in tokens]
    
    # Match tokens against pattern keys (sorted for determinism)
    pattern_keys = sorted(patterns.keys())
    for token in cleaned_tokens:
        for pattern_key in pattern_keys:
            if pattern_key.lower() in token.lower() or token.lower() in pattern_key.lower():
                return pattern_key
    
    return ""  # No match found

def extract_name_theme(shop_name: str, patterns: Optional[Dict[str, Dict]] = None) -> str:
    """
    Extract theme from shop name deterministically (e.g., 'Bamboo Cart #9' -> 'Bamboo').
    
    Args:
        shop_name: Shop name to extract theme from
        patterns: Dict of pattern names to pattern data (from taxonomy.shop_modifiers)
    
    Returns:
        Pattern name (e.g., "Bamboo") or "Bamboo" as default fallback
    """
    # If patterns dict provided, use helper function for matching
    if patterns:
        match = _match_name_patterns(shop_name, patterns)
        if match:
            return match
    
    # Fallback: hardcoded pattern list (for backward compatibility)
    tokens = shop_name.split()
    cleaned_tokens = [t.strip('#').rstrip('0123456789').strip() for t in tokens]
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
    broth: str,
    sentence_patterns: Optional[Dict[str, Any]] = None,
    taxonomy: Optional[Any] = None
) -> str:
    """Generate common description template."""
    # Use sentence patterns from config if available
    if sentence_patterns:
        menu_patterns = sentence_patterns.get("menu_item_patterns", {})
        base_patterns = menu_patterns.get("base_description", {}).get("patterns", [])
        
        if base_patterns and len(base_patterns) > 0:
            # Import placeholder substitution
            from src.synth.descriptions import _substitute_placeholders
            
            # Get descriptive labels from taxonomy or use defaults
            protein_desc = protein.replace('_', ' ')
            noodle_desc = noodle.replace('_', ' ')
            broth_desc = broth.replace('_', ' ')
            
            # Try to get descriptive phrases from taxonomy if available
            if taxonomy and hasattr(taxonomy, 'proteins') and hasattr(taxonomy, 'broths'):
                # Look up protein descriptive adjectives (taxonomy.proteins is Dict[str, Dict])
                protein_cat = taxonomy.proteins.get(protein, {})
                if protein_cat and isinstance(protein_cat, dict):
                    descriptive_adjs = protein_cat.get('descriptive_adjectives', [])
                    if descriptive_adjs:
                        protein_desc = f"{rng.choice(descriptive_adjs)} {protein_desc}"
                
                # Look up broth descriptive phrases (taxonomy.broths is Dict[str, Dict])
                broth_type = taxonomy.broths.get(broth, {})
                if broth_type and isinstance(broth_type, dict):
                    descriptive_phrases = broth_type.get('descriptive_phrases', [])
                    if descriptive_phrases:
                        broth_desc = rng.choice(descriptive_phrases)
            
            # Select a pattern and substitute
            pattern = rng.choice(base_patterns)
            # Fix: Ensure broth_desc includes "broth" for patterns that end with it
            # Pattern "Traditional X with Y in {{broth_desc}}" needs complete phrase
            pattern_stripped = pattern.rstrip()
            if pattern_stripped.endswith("{{broth_desc}}") and "broth" not in broth_desc.lower():
                broth_desc = f"{broth_desc} broth"
            
            context = {
                "protein": protein.replace('_', ' '),
                "protein_desc": protein_desc,
                "noodle": noodle.replace('_', ' '),
                "noodle_desc": noodle_desc,
                "broth": broth.replace('_', ' '),
                "broth_desc": broth_desc
            }
            result = _substitute_placeholders(pattern, context)
            # Ensure it ends with period
            if not result.endswith('.'):
                result += "."
            return result
    
    # Fallback to original hardcoded templates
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
    theme_data: Dict,
    sentence_patterns: Optional[Dict[str, Any]] = None,
    taxonomy: Optional[Any] = None
) -> str:
    """Generate unique description based on shop theme."""
    theme_words = theme_data.get("themes", [])
    specialty = rng.choice(theme_data.get("specialties", ["special"])) if theme_data.get("specialties") else "special"
    
    protein_label = protein.replace("_", " ")
    noodle_label = noodle.replace("_", " ")
    broth_label = broth.replace("_", " ")
    
    # Use sentence patterns from config if available
    if sentence_patterns:
        menu_patterns = sentence_patterns.get("menu_item_patterns", {})
        signature_patterns = menu_patterns.get("signature_variations", {}).get("patterns", [])
        
        if signature_patterns and len(signature_patterns) > 0:
            from src.synth.descriptions import _substitute_placeholders
            
            # Get descriptive labels
            protein_desc = protein_label
            noodle_desc = noodle_label
            broth_desc = broth_label
            
            # Try to get descriptive phrases from taxonomy if available
            if taxonomy and hasattr(taxonomy, 'proteins') and hasattr(taxonomy, 'broths'):
                # Look up protein descriptive adjectives (taxonomy.proteins is Dict[str, Dict])
                protein_cat = taxonomy.proteins.get(protein, {})
                if protein_cat and isinstance(protein_cat, dict):
                    descriptive_adjs = protein_cat.get('descriptive_adjectives', [])
                    if descriptive_adjs:
                        protein_desc = f"{rng.choice(descriptive_adjs)} {protein_desc}"
                
                # Look up broth descriptive phrases (taxonomy.broths is Dict[str, Dict])
                broth_type = taxonomy.broths.get(broth, {})
                if broth_type and isinstance(broth_type, dict):
                    descriptive_phrases = broth_type.get('descriptive_phrases', [])
                    if descriptive_phrases:
                        phrase = rng.choice(descriptive_phrases)
                        # Ensure phrase includes "broth" if it's a descriptive adjective/phrase
                        # Some patterns like "in {{broth_desc}}" expect a complete phrase
                        if "broth" not in phrase.lower():
                            broth_desc = f"{phrase} broth"
                        else:
                            broth_desc = phrase
            
            # Build base description first
            base_context = {
                "protein": protein_label,
                "protein_desc": protein_desc,
                "noodle": noodle_label,
                "noodle_desc": noodle_desc,
                "broth": broth_label,
                "broth_desc": broth_desc
            }
            
            # Generate base using common pattern
            base_patterns = menu_patterns.get("base_description", {}).get("patterns", [])
            if base_patterns:
                base_pattern = rng.choice(base_patterns)
                # Fix: Ensure broth_desc includes "broth" for patterns that end with it
                # Pattern "Traditional X with Y in {{broth_desc}}" needs complete phrase
                pattern_stripped = base_pattern.rstrip()
                if pattern_stripped.endswith("{{broth_desc}}") and "broth" not in broth_desc.lower():
                    broth_desc = f"{broth_desc} broth"
                    base_context["broth_desc"] = broth_desc
                
                base = _substitute_placeholders(base_pattern, base_context)
                # Fix: Ensure base description ends with proper punctuation or completes the thought
                # Some patterns like "Traditional X with Y in Z" might be incomplete if Z is just an adjective
                base = base.strip()
                # Check if base ends mid-sentence (ends with adjective without noun)
                # This is a heuristic fix - if base ends with descriptive words and pattern expects "broth", 
                # we might have already handled it above by appending "broth" to broth_desc
            else:
                base = f"{protein_desc} {noodle_desc} soup in {broth_desc} broth"
            
            # Build enhancement with theme words
            enhancement_parts = []
            if theme_words:
                enhancement_parts.extend(theme_words[:2])
            if specialty and specialty != "special":
                enhancement_parts.append(specialty)
            enhancement = ", ".join(enhancement_parts) if enhancement_parts else "distinctive style"
            
            # Use signature pattern
            pattern = rng.choice(signature_patterns)
            context = {
                "base": base,
                "enhancement": enhancement,
                "specialty": specialty,
                "theme": theme_words[0] if theme_words else "distinctive"
            }
            result = _substitute_placeholders(pattern, context)
            # #region agent log
            try:
                with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                    import json
                    f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H1", "location": f"{__file__}:243", "message": "Menu item description before punctuation fix", "data": {"result": result, "base": base, "enhancement": enhancement, "pattern": pattern}, "timestamp": int(time.time() * 1000)}) + "\n")
            except Exception:
                pass
            # #endregion
            if not result.endswith('.'):
                result += "."
            
            # Apply rhythm-aware enhancement if we have multiple sentences
            import re
            from src.synth.rhythm_aware import enhance_text_rhythm
            from src.harness.config import load_rhythm_thresholds
            sentences = [s.strip() for s in re.split(r'[.!?;]+', result) if s.strip()]
            # #region agent log
            try:
                with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                    import json
                    f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H2", "location": f"{__file__}:251", "message": "Menu item description before rhythm enhancement", "data": {"result": result, "sentence_count": len(sentences), "sentences": sentences}, "timestamp": int(time.time() * 1000)}) + "\n")
            except Exception:
                pass
            # #endregion
            if len(sentences) >= 2:
                # Use rhythm-aware enhancement to improve punctuation diversity
                rhythm_thresholds = load_rhythm_thresholds()
                result_before = result
                result = enhance_text_rhythm(
                    rng,
                    result,
                    target_variance=rhythm_thresholds.get("sentence_length_variance", 0.3),
                    target_diversity=rhythm_thresholds.get("punctuation_diversity", 0.5)
                )
                # #region agent log
                try:
                    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                        import json
                        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:260", "message": "Menu item description after rhythm enhancement", "data": {"result_before": result_before, "result_after": result, "changed": result_before != result}, "timestamp": int(time.time() * 1000)}) + "\n")
                except Exception:
                    pass
                # #endregion
            # #region agent log
            try:
                with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                    import json
                    f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:262", "message": "Menu item description final result", "data": {"final_result": result, "ends_with_period": result.endswith("."), "length": len(result)}, "timestamp": int(time.time() * 1000)}) + "\n")
            except Exception:
                pass
            # #endregion
            return result
    
    # Fallback to original hardcoded templates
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
    
    Rules:
    - Broths: single ingredient (always 1)
    - Noodles: single variant (always 1) - a dish has ONE type of noodle
    - Proteins: can have 1-3 variants (mixed proteins are common)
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
    elif category_type == "noodle":
        # Noodles: select only ONE variant (a dish has one type of noodle/carb)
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
            # Select exactly 1 variant
            selected_variant = rng.choice(variants)
            ingredients.append(IngredientPortion(
                ingredient_id=f"{category_id}_{selected_variant.replace(' ', '_').lower()}",
                label=selected_variant,
                role=category_type,
                weight_g=total_weight_g
            ))
    else:  # protein
        # Proteins: can have 1-3 variants (mixed proteins are common, e.g., pork meatballs + pork belly)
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

# Variation application helpers (C3.3)
def _apply_protein_swap(
    rng: Random,
    blueprint: Dict[str, Any],
    taxonomy: Taxonomy,
    shop_modifiers: ShopModifiers
) -> Tuple[str, str]:
    """
    Apply protein_swap variation to a blueprint.
    Returns: (new_protein_id, variation_description)
    """
    current_protein = blueprint["default_protein"]
    all_proteins = list(taxonomy.proteins.keys())
    # Exclude current protein
    available_proteins = [p for p in all_proteins if p != current_protein]
    
    if not available_proteins:
        return current_protein, ""
    
    new_protein = rng.choice(available_proteins)
    protein_label = taxonomy.proteins.get(new_protein, {}).get("label", new_protein.replace("_", " ").title())
    return new_protein, f"with {protein_label}"

def _apply_noodle_swap(
    rng: Random,
    blueprint: Dict[str, Any],
    taxonomy: Taxonomy,
    shop_modifiers: ShopModifiers
) -> Tuple[str, str]:
    """
    Apply noodle_swap variation to a blueprint.
    Returns: (new_noodle_id, variation_description)
    """
    current_noodle = blueprint["default_noodle"]
    all_noodles = list(taxonomy.noodles.keys())
    # Exclude current noodle
    available_noodles = [n for n in all_noodles if n != current_noodle]
    
    if not available_noodles:
        return current_noodle, ""
    
    new_noodle = rng.choice(available_noodles)
    noodle_label = taxonomy.noodles.get(new_noodle, {}).get("label", new_noodle.replace("_", " ").title())
    return new_noodle, f"with {noodle_label}"

def _apply_broth_twist(
    rng: Random,
    blueprint: Dict[str, Any],
    taxonomy: Taxonomy,
    shop_modifiers: ShopModifiers
) -> Tuple[str, str]:
    """
    Apply broth_twist variation to a blueprint.
    Returns: (new_broth_id, variation_description)
    """
    current_broth = blueprint["default_broth"]
    all_broths = list(taxonomy.broths.keys())
    # Exclude current broth
    available_broths = [b for b in all_broths if b != current_broth]
    
    if not available_broths:
        return current_broth, ""
    
    new_broth = rng.choice(available_broths)
    broth_label = taxonomy.broths.get(new_broth, {}).get("label", new_broth.replace("_", " ").title())
    return new_broth, f"in {broth_label}"

def _apply_signature_topping(
    rng: Random,
    blueprint: Dict[str, Any],
    taxonomy: Taxonomy,
    shop_modifiers: ShopModifiers
) -> Tuple[List[str], str]:
    """
    Apply signature_topping variation to a blueprint.
    Returns: (custom_modifiers_list, variation_description)
    """
    if not shop_modifiers.signature_modifiers:
        return [], ""
    
    # Select 1-2 signature modifiers
    num_modifiers = rng.choice([1, 2])
    selected = rng.sample(shop_modifiers.signature_modifiers, min(num_modifiers, len(shop_modifiers.signature_modifiers)))
    description = f"with {', '.join(selected)}"
    return selected, description

def _apply_custom_modifier(
    rng: Random,
    blueprint: Dict[str, Any],
    taxonomy: Taxonomy,
    shop_modifiers: ShopModifiers
) -> Tuple[List[str], str]:
    """
    Apply custom_modifier variation to a blueprint.
    Returns: (custom_modifiers_list, variation_description)
    """
    # Combine themes and specialties for custom modifiers
    all_modifiers = shop_modifiers.themes + shop_modifiers.specialties
    if not all_modifiers:
        return [], ""
    
    # Select 1-2 modifiers
    num_modifiers = rng.choice([1, 2])
    selected = rng.sample(all_modifiers, min(num_modifiers, len(all_modifiers)))
    description = f"({', '.join(selected)})"
    return selected, description

def generate_common_menu_items(
    rng: Random,
    taxonomy: Taxonomy,
    archetype: Dict[str, Any],
    count: int,
    price_band: str,
    shop_traits: Dict[str, int] = None,
    nutrition_config: Optional[Dict] = None,
    phrase_templates: Optional[Dict[str, Any]] = None,
    sentence_patterns: Optional[Dict[str, Any]] = None
) -> List[MenuItem]:
    """
    Generate 80% common menu items from archetype blueprints.
    
    Args:
        archetype: Archetype dict with common_items blueprints
        count: Number of items to generate (should match archetype.common_items count)
    """
    items = []
    blueprints = archetype.get("common_items", [])
    
    if not blueprints:
        # Fallback: generate without archetype (old behavior)
        return _generate_common_items_fallback(
            rng, taxonomy, count, price_band, shop_traits, nutrition_config,
            phrase_templates, sentence_patterns
        )
    
    # Select blueprints (deterministically, use count)
    selected_blueprints = rng.sample(blueprints, min(count, len(blueprints)))
    
    for i, blueprint in enumerate(selected_blueprints):
        # Use blueprint defaults
        protein = blueprint["default_protein"]
        noodle = blueprint["default_noodle"]
        broth = blueprint["default_broth"]
        base_name = blueprint["base_name"]
        item_id = blueprint["item_id"]
        
        # Generate description from common templates
        description = _generate_common_description(rng, protein, noodle, broth, sentence_patterns, taxonomy)
        
        # Enhance with trait-based details if traits available
        if shop_traits:
            from src.synth.descriptions import enhance_menu_item_description
            description = enhance_menu_item_description(
                rng, description, protein, noodle, broth, shop_traits, is_unique=False,
                phrase_templates=phrase_templates
            )
        
        # Generate ingredient portions (simplified - no weights for MVP)
        ingredient_weights = []
        nutrition = None
        
        protein_data = taxonomy.proteins.get(protein, {})
        noodle_data = taxonomy.noodles.get(noodle, {})
        broth_data = taxonomy.broths.get(broth, {})
        
        # Use granular variants from taxonomy for ingredient display
        # Use placeholder weights (0.0) since we're not calculating actual weights in MVP
        protein_ingredients = _breakdown_category_to_ingredients(rng, protein, protein_data, 0.0, "protein")
        noodle_ingredients = _breakdown_category_to_ingredients(rng, noodle, noodle_data, 0.0, "noodle")
        broth_ingredients = _breakdown_category_to_ingredients(rng, broth, broth_data, 0.0, "broth")
        
        ingredient_weights.extend(protein_ingredients)
        ingredient_weights.extend(noodle_ingredients)
        ingredient_weights.extend(broth_ingredients)
        
        items.append(MenuItem(
            id=f"common-{i+1}",
            name=base_name,  # Use blueprint base_name
            description=description,
            protein=protein,
            noodle=noodle,
            broth=broth,
            price_range=price_band,
            is_unique=False,
            origin_id=item_id,  # Set origin_id from blueprint
            variation_kind=None,  # Common items have no variation
            spice_level=rng.randint(20, 80),
            ingredient_weights=ingredient_weights,
            nutrition=nutrition
        ))
    
    return items

def _generate_common_items_fallback(
    rng: Random,
    taxonomy: Taxonomy,
    count: int,
    price_band: str,
    shop_traits: Dict[str, int] = None,
    nutrition_config: Optional[Dict] = None,
    phrase_templates: Optional[Dict[str, Any]] = None,
    sentence_patterns: Optional[Dict[str, Any]] = None
) -> List[MenuItem]:
    """Fallback: generate common items without archetype (old behavior)."""
    items = []
    common_proteins = [p for p, data in taxonomy.proteins.items() if data.get("common", True)]
    common_noodles = [n for n, data in taxonomy.noodles.items() if data.get("common", True)]
    common_broths = [b for b, data in taxonomy.broths.items() if data.get("common", True)]
    
    if not common_proteins or not common_noodles or not common_broths:
        common_proteins = list(taxonomy.proteins.keys())
        common_noodles = list(taxonomy.noodles.keys())
        common_broths = list(taxonomy.broths.keys())
    
    for i in range(count):
        protein = rng.choice(common_proteins)
        noodle = rng.choice(common_noodles)
        broth = rng.choice(common_broths)
        
        description = _generate_common_description(rng, protein, noodle, broth, sentence_patterns, taxonomy)
        
        if shop_traits:
            from src.synth.descriptions import enhance_menu_item_description
            description = enhance_menu_item_description(
                rng, description, protein, noodle, broth, shop_traits, is_unique=False,
                phrase_templates=phrase_templates
            )
        
        ingredient_weights = []
        protein_data = taxonomy.proteins.get(protein, {})
        noodle_data = taxonomy.noodles.get(noodle, {})
        broth_data = taxonomy.broths.get(broth, {})
        
        # Use granular variants from taxonomy for ingredient display
        # Use placeholder weights (0.0) since we're not calculating actual weights in MVP
        protein_ingredients = _breakdown_category_to_ingredients(rng, protein, protein_data, 0.0, "protein")
        noodle_ingredients = _breakdown_category_to_ingredients(rng, noodle, noodle_data, 0.0, "noodle")
        broth_ingredients = _breakdown_category_to_ingredients(rng, broth, broth_data, 0.0, "broth")
        
        ingredient_weights.extend(protein_ingredients)
        ingredient_weights.extend(noodle_ingredients)
        ingredient_weights.extend(broth_ingredients)
        
        items.append(MenuItem(
            id=f"common-{i+1}",
            name=_generate_item_name(rng, protein, noodle),
            description=description,
            protein=protein,
            noodle=noodle,
            broth=broth,
            price_range=price_band,
            is_unique=False,
            origin_id="",  # No origin for fallback
            variation_kind=None,
            spice_level=rng.randint(20, 80),
            ingredient_weights=ingredient_weights,
            nutrition=None
        ))
    
    return items

def generate_unique_menu_items(
    rng: Random,
    taxonomy: Taxonomy,
    archetype: Dict[str, Any],
    shop_modifiers: ShopModifiers,
    count: int,
    price_band: str,
    existing_items: List[MenuItem],
    shop_traits: Dict[str, int] = None,
    nutrition_config: Optional[Dict] = None,
    phrase_templates: Optional[Dict[str, Any]] = None,
    sentence_patterns: Optional[Dict[str, Any]] = None
) -> List[MenuItem]:
    """
    Generate 20% unique menu items by applying variations to archetype blueprints.
    
    Args:
        archetype: Archetype dict with common_items blueprints
        count: Number of unique items to generate
    """
    items = []
    blueprints = archetype.get("common_items", [])
    
    if not blueprints:
        # Fallback: generate without archetype (old behavior)
        return _generate_unique_items_fallback(
            rng, taxonomy, shop_modifiers, count, price_band, existing_items, shop_traits, nutrition_config,
            phrase_templates, sentence_patterns
        )
    
    # Select blueprints to vary (deterministically)
    selected_blueprints = rng.sample(blueprints, min(count, len(blueprints)))
    
    for i, blueprint in enumerate(selected_blueprints):
        # Get blueprint defaults
        base_protein = blueprint["default_protein"]
        base_noodle = blueprint["default_noodle"]
        base_broth = blueprint["default_broth"]
        base_name = blueprint["base_name"]
        item_id = blueprint["item_id"]
        allowed_variations = blueprint.get("allowed_variations", [])
        
        # Select one variation to apply
        if not allowed_variations:
            # No variations allowed, use blueprint as-is but mark as unique
            variation_kind = "custom_modifier"
            protein = base_protein
            noodle = base_noodle
            broth = base_broth
            custom_modifiers = shop_modifiers.themes[:1] if shop_modifiers.themes else []
            variation_desc = ""
        else:
            variation_kind = rng.choice(allowed_variations)
            protein = base_protein
            noodle = base_noodle
            broth = base_broth
            custom_modifiers = []
            variation_desc = ""
            
            # Apply the selected variation
            if variation_kind == "protein_swap":
                protein, variation_desc = _apply_protein_swap(rng, blueprint, taxonomy, shop_modifiers)
            elif variation_kind == "noodle_swap":
                noodle, variation_desc = _apply_noodle_swap(rng, blueprint, taxonomy, shop_modifiers)
            elif variation_kind == "broth_twist":
                broth, variation_desc = _apply_broth_twist(rng, blueprint, taxonomy, shop_modifiers)
            elif variation_kind == "signature_topping":
                custom_modifiers, variation_desc = _apply_signature_topping(rng, blueprint, taxonomy, shop_modifiers)
            elif variation_kind == "custom_modifier":
                custom_modifiers, variation_desc = _apply_custom_modifier(rng, blueprint, taxonomy, shop_modifiers)
        
        # Generate description using the final protein/noodle/broth values
        # (variation_desc is only for the name, not the description)
        description = _generate_common_description(rng, protein, noodle, broth, sentence_patterns, taxonomy)
        
        # Enhance with trait-based details if traits available
        if shop_traits:
            from src.synth.descriptions import enhance_menu_item_description
            description = enhance_menu_item_description(
                rng, description, protein, noodle, broth, shop_traits, is_unique=True,
                phrase_templates=phrase_templates
            )
        
        # Ensure uniqueness by checking similarity
        if _is_too_similar(description, existing_items):
            description = _vary_description(rng, description)
        
        # Generate ingredient portions
        ingredient_weights = []
        nutrition = None
        
        protein_data = taxonomy.proteins.get(protein, {})
        noodle_data = taxonomy.noodles.get(noodle, {})
        broth_data = taxonomy.broths.get(broth, {})
        
        # Use granular variants from taxonomy for ingredient display
        # Use placeholder weights (0.0) since we're not calculating actual weights in MVP
        protein_ingredients = _breakdown_category_to_ingredients(rng, protein, protein_data, 0.0, "protein")
        noodle_ingredients = _breakdown_category_to_ingredients(rng, noodle, noodle_data, 0.0, "noodle")
        broth_ingredients = _breakdown_category_to_ingredients(rng, broth, broth_data, 0.0, "broth")
        
        ingredient_weights.extend(protein_ingredients)
        ingredient_weights.extend(noodle_ingredients)
        ingredient_weights.extend(broth_ingredients)
        
        # Generate name: base_name + variation description
        item_name = base_name
        if variation_desc:
            item_name = f"{base_name} {variation_desc}"
        
        items.append(MenuItem(
            id=f"unique-{i+1}",
            name=item_name,
            description=description,
            protein=protein,
            noodle=noodle,
            broth=broth,
            price_range=price_band,
            is_unique=True,
            origin_id=item_id,  # Set origin_id from blueprint
            variation_kind=variation_kind,  # Set variation_kind
            spice_level=rng.randint(10, 100),
            custom_modifiers=custom_modifiers,
            ingredient_weights=ingredient_weights,
            nutrition=nutrition
        ))
    
    return items

def _generate_unique_items_fallback(
    rng: Random,
    taxonomy: Taxonomy,
    shop_modifiers: ShopModifiers,
    count: int,
    price_band: str,
    existing_items: List[MenuItem],
    shop_traits: Dict[str, int] = None,
    nutrition_config: Optional[Dict] = None,
    phrase_templates: Optional[Dict[str, Any]] = None,
    sentence_patterns: Optional[Dict[str, Any]] = None
) -> List[MenuItem]:
    """Fallback: generate unique items without archetype (old behavior)."""
    items = []
    theme = extract_name_theme(shop_name="", patterns=taxonomy.shop_modifiers)
    theme_data = taxonomy.shop_modifiers.get(theme, {})
    
    all_proteins = list(taxonomy.proteins.keys())
    all_noodles = list(taxonomy.noodles.keys())
    all_broths = list(taxonomy.broths.keys())
    
    for i in range(count):
        if theme_data.get("specialties"):
            protein = _select_for_theme(rng, all_proteins, theme_data, taxonomy)
            noodle = _select_for_theme(rng, all_noodles, theme_data, taxonomy)
            broth = _select_for_theme(rng, all_broths, theme_data, taxonomy)
        else:
            protein = rng.choice(all_proteins)
            noodle = rng.choice(all_noodles)
            broth = rng.choice(all_broths)
        
        description = _generate_unique_description(
            rng, protein, noodle, broth, shop_modifiers, theme_data,
            sentence_patterns, taxonomy
        )
        
        if shop_traits:
            from src.synth.descriptions import enhance_menu_item_description
            description = enhance_menu_item_description(
                rng, description, protein, noodle, broth, shop_traits, is_unique=True,
                phrase_templates=phrase_templates
            )
        
        if _is_too_similar(description, existing_items):
            description = _vary_description(rng, description)
        
        ingredient_weights = []
        protein_data = taxonomy.proteins.get(protein, {})
        noodle_data = taxonomy.noodles.get(noodle, {})
        broth_data = taxonomy.broths.get(broth, {})
        
        # Use granular variants from taxonomy for ingredient display
        # Use placeholder weights (0.0) since we're not calculating actual weights in MVP
        protein_ingredients = _breakdown_category_to_ingredients(rng, protein, protein_data, 0.0, "protein")
        noodle_ingredients = _breakdown_category_to_ingredients(rng, noodle, noodle_data, 0.0, "noodle")
        broth_ingredients = _breakdown_category_to_ingredients(rng, broth, broth_data, 0.0, "broth")
        
        ingredient_weights.extend(protein_ingredients)
        ingredient_weights.extend(noodle_ingredients)
        ingredient_weights.extend(broth_ingredients)
        
        items.append(MenuItem(
            id=f"unique-{i+1}",
            name=_generate_unique_item_name(rng, protein, noodle, theme),
            description=description,
            protein=protein,
            noodle=noodle,
            broth=broth,
            price_range=price_band,
            is_unique=True,
            origin_id="",  # No origin for fallback
            variation_kind=None,
            spice_level=rng.randint(10, 100),
            custom_modifiers=theme_data.get("themes", [])[:2],
            ingredient_weights=ingredient_weights,
            nutrition=None
        ))
    
    return items

def generate_shop_menu(
    rng: Random,
    taxonomy: Taxonomy,
    shop_name: str,
    price_band: str,
    shop_modifiers: ShopModifiers,
    shop_traits: Dict[str, int] = None,
    nutrition_config: Optional[Dict] = None,
    phrase_templates: Optional[Dict[str, Any]] = None,
    sentence_patterns: Optional[Dict[str, Any]] = None
) -> Tuple[List[MenuItem], str]:
    """
    Generate complete menu (80% common, 20% unique) using archetype system.
    """
    # Select archetype for this shop
    archetype_id = select_archetype(
        rng,
        shop_traits if shop_traits else {},
        shop_modifiers,
        taxonomy
    )
    
    if not archetype_id or not taxonomy.menu_archetypes or archetype_id not in taxonomy.menu_archetypes:
        # Fallback: generate without archetype (old behavior)
        return _generate_shop_menu_fallback(
            rng, taxonomy, shop_name, price_band, shop_modifiers, shop_traits, nutrition_config,
            phrase_templates, sentence_patterns
        )
    
    archetype = taxonomy.menu_archetypes[archetype_id]
    
    # Get menu structure from config
    menu_config = taxonomy.menu_structure or {
        "common_items": 8,
        "unique_items": 2,
        "total_items": 10
    }
    
    common_count = menu_config.get("common_items", 8)
    unique_count = menu_config.get("unique_items", 2)
    
    # Generate common items from archetype
    common_items = generate_common_menu_items(
        rng, taxonomy, archetype, common_count, price_band,
        shop_traits if shop_traits else {}, nutrition_config,
        phrase_templates=phrase_templates, sentence_patterns=sentence_patterns
    )
    
    # Generate unique items by varying archetype items
    unique_items = generate_unique_menu_items(
        rng, taxonomy, archetype, shop_modifiers, unique_count, price_band,
        common_items, shop_traits if shop_traits else {}, nutrition_config,
        phrase_templates=phrase_templates, sentence_patterns=sentence_patterns
    )
    
    # Combine and ensure counts match (allow ±1 for rounding)
    all_items = common_items + unique_items
    total_expected = menu_config.get("total_items", 10)
    
    # Adjust if needed (should be rare)
    if len(all_items) < total_expected:
        # Add more common items if short
        needed = total_expected - len(all_items)
        additional = generate_common_menu_items(
            rng, taxonomy, archetype, needed, price_band,
            shop_traits if shop_traits else {}, nutrition_config,
            phrase_templates=phrase_templates, sentence_patterns=sentence_patterns
        )
        all_items.extend(additional)
    elif len(all_items) > total_expected:
        # Trim if over (keep unique items)
        all_items = common_items[:total_expected - len(unique_items)] + unique_items
    
    # Select signature dish (prefer unique items)
    signature = None
    if unique_items:
        signature = unique_items[0].name
    elif common_items:
        signature = common_items[0].name
    
    return all_items, signature

def select_signature_dish(
    rng: Random,
    menu_items: List[MenuItem]
) -> Optional[str]:
    """
    Select a signature dish from a menu.
    
    Preference order:
    1. Prefer unique items (is_unique=True)
    2. If no unique items, pick first common item
    3. If menu is empty, return None
    
    Args:
        rng: Random number generator (for deterministic selection if multiple unique items)
        menu_items: List of menu items
        
    Returns:
        Signature dish name, or None if menu is empty
    """
    if not menu_items:
        return None
    
    # Prefer unique items
    unique_items = [item for item in menu_items if item.is_unique]
    
    if unique_items:
        # If multiple unique items, select deterministically (first one, or random from seed)
        # For determinism, use first unique item (stable order)
        return unique_items[0].name
    
    # Fallback to first common item
    return menu_items[0].name

def _generate_shop_menu_fallback(
    rng: Random,
    taxonomy: Taxonomy,
    shop_name: str,
    price_band: str,
    shop_modifiers: ShopModifiers,
    shop_traits: Dict[str, int] = None,
    phrase_templates: Optional[Dict[str, Any]] = None,
    sentence_patterns: Optional[Dict[str, Any]] = None,
    nutrition_config: Optional[Dict] = None
) -> Tuple[List[MenuItem], str]:
    """Fallback: generate menu without archetype (old behavior)."""
    menu_config = taxonomy.menu_structure or {
        "common_items": 8,
        "unique_items": 2
    }
    
    common_count = menu_config.get("common_items", 8)
    unique_count = menu_config.get("unique_items", 2)
    
    # Use old generation functions (without archetype)
    common_items = _generate_common_items_fallback(
        rng, taxonomy, common_count, price_band,
        shop_traits if shop_traits else {}, nutrition_config
    )
    unique_items = _generate_unique_items_fallback(
        rng, taxonomy, shop_modifiers, unique_count, price_band,
        common_items, shop_traits if shop_traits else {}, nutrition_config
    )
    
    all_items = common_items + unique_items
    signature = select_signature_dish(rng, all_items)
    
    return all_items, signature
