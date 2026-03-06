from __future__ import annotations
from typing import Dict, List, Optional, Any
import re
from pathlib import Path
from random import Random
from src.schema.models import ShopModifiers, Shop, TraitEstimate, ShopDescriptions, DescriptionBlock
from src.synth.description_taxonomy import (
    load_description_taxonomy,
    generate_front_description_components,
    generate_interior_description_components,
    generate_kitchen_description_components,
    generate_ingredients_description_components
)
from src.synth.rhythm_aware import combine_with_rhythm, enhance_text_rhythm
from src.harness.config import load_rhythm_thresholds


def _substitute_placeholders(pattern: str, context: Dict[str, Any]) -> str:
    """
    Substitute placeholders in pattern string with values from context.
    
    Supports:
    - {{var}} - simple substitution
    - {{var|filter}} - apply filter (title, capitalize, lower)
    
    Args:
        pattern: Pattern string with placeholders
        context: Dictionary of variable values
    
    Returns:
        String with placeholders replaced
    """
    def replace_placeholder(match):
        full_match = match.group(0)  # {{var}} or {{var|filter}}
        content = match.group(1)  # var or var|filter
        
        if '|' in content:
            var_name, filter_name = content.split('|', 1)
            filter_name = filter_name.strip()
        else:
            var_name = content.strip()
            filter_name = None
        
        # Get value from context
        value = context.get(var_name, "")
        if value is None:
            value = ""
        
        # Convert to string if not already
        if not isinstance(value, str):
            value = str(value)
        
        # Apply filter
        if filter_name:
            if filter_name == "title":
                value = value.title()
            elif filter_name == "capitalize":
                value = value.capitalize()
            elif filter_name == "lower":
                value = value.lower()
            elif filter_name == "upper":
                value = value.upper()
        
        return value
    
    # Match {{var}} or {{var|filter}} patterns
    pattern_re = r'\{\{([^}]+)\}\}'
    result = re.sub(pattern_re, replace_placeholder, pattern)
    return result


def _apply_sentence_patterns(
    rng: Random,
    components: List[Dict[str, str]],
    patterns_config: Dict[str, Any],
    area: Optional[str] = None,
    rhythm_thresholds: Optional[Dict[str, float]] = None
) -> List[DescriptionBlock]:
    """
    Apply sentence patterns to combine components into full descriptions.
    
    Uses rhythm-aware combination when multiple components are present to ensure
    varied sentence lengths and punctuation diversity.
    
    Args:
        rng: Random number generator
        components: List of component dicts with category and text
        patterns_config: Dictionary with 'patterns' key containing pattern strings
        area: Optional area name for patterns that use {{area}}
        rhythm_thresholds: Optional dict with 'sentence_length_variance' and 'punctuation_diversity'
    
    Returns:
        List of DescriptionBlock objects with combined text
    """
    if not components:
        return []
    
    # Extract component texts for rhythm-aware combination
    component_texts = [comp.get("text", "").strip() for comp in components if comp.get("text", "").strip()]
    
    # If we have multiple components, try rhythm-aware combination
    if len(component_texts) >= 2:
        # Get rhythm thresholds (load from policy if not provided)
        if rhythm_thresholds is None:
            rhythm_thresholds = load_rhythm_thresholds()
        min_variance = rhythm_thresholds.get("sentence_length_variance", 0.3)
        min_diversity = rhythm_thresholds.get("punctuation_diversity", 0.5)
        
        # #region agent log
        try:
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:{100}", "message": "Rhythm-aware combination triggered", "data": {"component_count": len(component_texts), "min_variance": min_variance, "min_diversity": min_diversity}, "timestamp": int(time.time() * 1000)}) + "\n")
        except Exception:
            pass
        # #endregion
        
        # Try rhythm-aware combination
        try:
            combined_text = combine_with_rhythm(
                rng,
                component_texts,
                min_variance=min_variance,
                min_punct_diversity=min_diversity
            )
            
            # Return as single DescriptionBlock with rhythm-aware text
            return [DescriptionBlock(category="general", text=combined_text)]
        except Exception:
            # Fallback to original pattern-based approach
            pass
    
    # Fallback: use original pattern-based approach
    patterns = patterns_config.get("patterns", [])
    if not patterns:
        # Fallback: just convert components to blocks
        return [DescriptionBlock(category=comp.get("category", "general"), text=comp.get("text", "")) for comp in components]
    
    # Build context from components
    context = {}
    for comp in components:
        category = comp.get("category", "general")
        text = comp.get("text", "")
        context[category] = text
    
    # Add area if provided
    if area:
        context["area"] = area
    
    # Select a pattern and apply it
    pattern = rng.choice(patterns)
    combined_text = _substitute_placeholders(pattern, context)
    
    # Return as single DescriptionBlock
    return [DescriptionBlock(category="general", text=combined_text)]


def generate_shop_descriptions(
    rng: Random,
    shop: Shop,
    modifiers: ShopModifiers,
    description_taxonomy: Optional[Dict] = None,
    sentence_patterns: Optional[Dict[str, Any]] = None,
    persona: Optional[Any] = None
) -> ShopDescriptions:
    """Generate detailed shop descriptions using taxonomy or fallback to templates. Always returns structured format."""
    traits = shop.truth_traits
    
    if description_taxonomy:
        # Use taxonomy-based generation (already returns List[Dict[str, str]])
        # D1.2: Inject signature_modifiers into descriptions (in INGREDIENTS, not FRONT)
        front_components_dict = generate_front_description_components(
            rng, description_taxonomy, traits, modifiers.themes, None  # Don't pass signature_modifiers to front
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
        
        # Apply persona-aware language selection if persona provided
        persona_preferred_adjs = []
        persona_emphasis_phrases = []
        if persona:
            # Handle both Persona object and dict
            if hasattr(persona, 'language_style'):
                language_style = persona.language_style
            elif isinstance(persona, dict):
                language_style = persona.get('language_style', {})
            else:
                language_style = {}
            
            if language_style:
                if isinstance(language_style, dict):
                    persona_preferred_adjs = language_style.get('preferred_adjectives', [])
                    persona_emphasis_phrases = language_style.get('emphasis_phrases', [])
                else:
                    persona_preferred_adjs = getattr(language_style, 'preferred_adjectives', [])
                    persona_emphasis_phrases = getattr(language_style, 'emphasis_phrases', [])
        
        # Apply persona preferences to component selection
        if persona_preferred_adjs:
            # Weight components that contain persona-preferred adjectives
            front_components_dict = _apply_persona_weighting(
                rng, front_components_dict, persona_preferred_adjs
            )
            interior_components_dict = _apply_persona_weighting(
                rng, interior_components_dict, persona_preferred_adjs
            )
            # Kitchen and ingredients less affected by persona language
        
        # Apply sentence patterns if available (F2.2)
        if sentence_patterns:
            shop_patterns = sentence_patterns.get("shop_description_patterns", {})
            
            # Rhythm thresholds (load from policy bundle)
            rhythm_thresholds = load_rhythm_thresholds()
            
            # Apply patterns to combine components into full descriptions with rhythm awareness
            front_blocks = _apply_sentence_patterns(rng, front_components_dict, shop_patterns.get("front", {}), shop.area, rhythm_thresholds)
            interior_blocks = _apply_sentence_patterns(rng, interior_components_dict, shop_patterns.get("interior", {}), None, rhythm_thresholds)
            kitchen_blocks = _apply_sentence_patterns(rng, kitchen_components_dict, shop_patterns.get("kitchen", {}), None, rhythm_thresholds)
            ingredients_blocks = _apply_sentence_patterns(rng, ingredients_components_dict, shop_patterns.get("ingredients", {}), None, rhythm_thresholds)
        else:
            # Convert Dict format to DescriptionBlock objects (fallback)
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

def _apply_persona_weighting(
    rng: Random,
    components: List[Dict[str, str]],
    preferred_adjectives: List[str],
) -> List[Dict[str, str]]:
    """
    Weight component selection based on persona preferred adjectives.
    
    Components containing preferred adjectives are more likely to be selected.
    
    Args:
        rng: Random number generator
        components: List of component dictionaries with 'text' field
        preferred_adjectives: List of preferred adjectives from persona
    
    Returns:
        Weighted list of components (preferred ones may appear more often)
    """
    if not preferred_adjectives or not components:
        return components
    
    # Score each component based on preferred adjectives
    scored_components = []
    for comp in components:
        text = comp.get("text", "").lower()
        score = 1.0  # Base score
        
        # Boost score if component contains preferred adjectives
        for adj in preferred_adjectives:
            if adj.lower() in text:
                score += 2.0  # Significant boost
        
        scored_components.append((comp, score))
    
    # Weighted selection: components with higher scores more likely
    total_score = sum(score for _, score in scored_components)
    if total_score == 0:
        return components
    
    # Select components based on weighted scores
    rand_val = rng.uniform(0, total_score)
    cumulative = 0.0
    
    for comp, score in scored_components:
        cumulative += score
        if rand_val <= cumulative:
            # Return component, but keep original list structure
            # For now, just return original list (weighting affects selection order)
            break
    
    # Reorder components to prefer those with preferred adjectives
    preferred = [c for c, s in scored_components if s > 1.0]
    others = [c for c, s in scored_components if s == 1.0]
    
    # Mix preferred and others, but prefer preferred
    if preferred:
        # Return preferred first, then others
        return preferred + others
    return components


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
    
    # Generate components separately for rhythm-aware combination
    if specialty_mod:
        # Multi-sentence: combine with rhythm
        rhythm_thresholds = load_rhythm_thresholds()
        components = [
            f"{rng.choice(kitchen_clean).capitalize()} with {rng.choice(efficiency)} workflow",
            f"{specialty_mod.capitalize()}"
        ]
        return combine_with_rhythm(
            rng,
            components,
            min_variance=rhythm_thresholds.get("sentence_length_variance", 0.3),
            min_punct_diversity=rhythm_thresholds.get("punctuation_diversity", 0.5),
            max_attempts=10
        )
    else:
        # Single sentence: return as-is
        templates = [
            f"{rng.choice(kitchen_clean).capitalize()} with {rng.choice(efficiency)} workflow.",
            f"The cooking area is {rng.choice(efficiency)} and maintains {rng.choice(kitchen_clean)}.",
            f"{rng.choice(kitchen_clean).capitalize()}, {rng.choice(efficiency)}.",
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
    
    # Generate components separately for rhythm-aware combination
    if specialty_ingredient:
        # Multi-sentence: combine with rhythm
        # Create base sentence components
        base_options = [
            f"Uses {rng.choice(quality_desc)} with {rng.choice(protein_focus)}",
            f"{rng.choice(quality_desc).capitalize()} form the base, with {rng.choice(protein_focus)}",
            f"Ingredients are {rng.choice(quality_desc)} and prepared in a {rng.choice(oil_desc)} style"
        ]
        base_sentence = rng.choice(base_options)
        
        # Add oil preparation if not already included
        if "prepared" not in base_sentence.lower():
            components = [
                base_sentence,
                f"{rng.choice(oil_desc).capitalize()} preparation",
                specialty_ingredient.capitalize()
            ]
        else:
            components = [
                base_sentence,
                specialty_ingredient.capitalize()
            ]
        
        rhythm_thresholds = load_rhythm_thresholds()
        return combine_with_rhythm(
            rng,
            components,
            min_variance=rhythm_thresholds.get("sentence_length_variance", 0.3),
            min_punct_diversity=rhythm_thresholds.get("punctuation_diversity", 0.5),
            max_attempts=10
        )
    else:
        # Single or two sentences: check and combine if needed
        templates = [
            f"Uses {rng.choice(quality_desc)} with {rng.choice(protein_focus)}. {rng.choice(oil_desc).capitalize()} preparation.",
            f"{rng.choice(quality_desc).capitalize()} form the base, with {rng.choice(protein_focus)}.",
            f"Ingredients are {rng.choice(quality_desc)} and prepared in a {rng.choice(oil_desc)} style.",
        ]
        result = rng.choice(templates)
        
        # Check if result has multiple sentences and apply rhythm enhancement
        sentences = [s.strip() for s in re.split(r'[.!?;]+', result) if s.strip()]
        if len(sentences) >= 2:
            rhythm_thresholds = load_rhythm_thresholds()
            components = [s.strip() for s in sentences if s.strip()]
            return combine_with_rhythm(
                rng,
                components,
                min_variance=rhythm_thresholds.get("sentence_length_variance", 0.3),
                min_punct_diversity=rhythm_thresholds.get("punctuation_diversity", 0.5),
                max_attempts=10
            )
        
        return result

def enhance_menu_item_description(
    rng: Random,
    base_description: str,
    protein: str,
    noodle: str,
    broth: str,
    shop_traits: Dict[str, int],
    is_unique: bool = False,
    phrase_templates: Optional[Dict[str, Any]] = None,
    persona: Optional[Any] = None
) -> str:
    """Enhance a menu item description with ingredient details."""
    spice_level = shop_traits.get("spice_heat", 50)
    oiliness = shop_traits.get("oiliness", 50)
    
    # Extract persona language preferences if available
    persona_preferred_adjs = []
    if persona:
        if hasattr(persona, 'language_style'):
            language_style = persona.language_style
        elif isinstance(persona, dict):
            language_style = persona.get('language_style', {})
        else:
            language_style = {}
        
        if language_style:
            if isinstance(language_style, dict):
                persona_preferred_adjs = language_style.get('preferred_adjectives', [])
            else:
                persona_preferred_adjs = getattr(language_style, 'preferred_adjectives', [])
    
    # Load phrase templates from config if provided, otherwise use fallback
    if phrase_templates:
        spice_levels = phrase_templates.get("spice_levels", {})
        oiliness_levels = phrase_templates.get("oiliness_levels", {})
        preparation_styles = phrase_templates.get("preparation_styles", {})
        menu_item_templates = phrase_templates.get("menu_item_templates", {})
        
        # Get spice descriptors
        level = _get_trait_level(spice_level)
        spice_level_data = spice_levels.get(level, {})
        spice_desc = spice_level_data.get("adjectives", ["spiced"])
        
        # Prefer persona adjectives if they match spice level
        if persona_preferred_adjs:
            # Filter spice descriptors to prefer persona adjectives
            persona_matching = [adj for adj in spice_desc if any(pa.lower() in adj.lower() or adj.lower() in pa.lower() for pa in persona_preferred_adjs)]
            if persona_matching:
                # Boost persona-matching adjectives (prepend them)
                spice_desc = persona_matching + [adj for adj in spice_desc if adj not in persona_matching]
        
        # Get oiliness descriptors (prefer phrases, fallback to adjectives)
        oil_level_data = oiliness_levels.get(level, {})
        oil_desc = oil_level_data.get("phrases", oil_level_data.get("adjectives", ["balanced"]))
        
        # Prefer persona adjectives for oiliness if available
        if persona_preferred_adjs:
            persona_matching = [desc for desc in oil_desc if any(pa.lower() in desc.lower() or desc.lower() in pa.lower() for pa in persona_preferred_adjs)]
            if persona_matching:
                oil_desc = persona_matching + [desc for desc in oil_desc if desc not in persona_matching]
        
        # Get signature prefix if unique
        signature_style = preparation_styles.get("signature", {})
        signature_prefixes = signature_style.get("prefixes", ["House specialty", "Signature preparation", "Unique take"])
        enhancement_prefix = f"{rng.choice(signature_prefixes)} - " if is_unique else ""
        
        # Try to use enhancement patterns from config
        enhancement_patterns = menu_item_templates.get("enhancement_patterns", [])
        if enhancement_patterns and isinstance(enhancement_patterns, list) and len(enhancement_patterns) > 0:
            # Use first pattern structure (can be expanded later)
            pattern_data = enhancement_patterns[0] if isinstance(enhancement_patterns[0], dict) else {"pattern": enhancement_patterns[0]}
            pattern = pattern_data.get("pattern", "{{base}}. {{spice_adjective|capitalize}} with {{oil_adjective}} broth.")
            
            base_clean = base_description.rstrip('. ')
            context = {
                "base": base_clean,
                "spice_adjective": rng.choice(spice_desc),
                "oil_adjective": rng.choice(oil_desc),
                "signature_prefix": enhancement_prefix.rstrip(" - ") if enhancement_prefix else ""
            }
            combined_text = _substitute_placeholders(pattern, context)
            
            # Apply rhythm-aware combination if we have multiple sentences
            import re
            from src.synth.rhythm_aware import combine_with_rhythm, enhance_text_rhythm
            
            sentences = [s.strip() for s in re.split(r'[.!?;]+', combined_text) if s.strip()]
            if len(sentences) >= 2:
                # Try to use combine_with_rhythm to vary sentence lengths
                # Extract components (base sentence and enhancement sentence)
                components = [s.strip() for s in sentences if s.strip()]
                if len(components) >= 2:
                    # Use combine_with_rhythm to create better rhythm
                    rhythm_thresholds = load_rhythm_thresholds()
                    combined_text = combine_with_rhythm(
                        rng,
                        components,
                        min_variance=rhythm_thresholds.get("sentence_length_variance", 0.3),
                        min_punct_diversity=rhythm_thresholds.get("punctuation_diversity", 0.5),
                        max_attempts=10
                    )
                else:
                    # Fallback to enhance_text_rhythm if combine fails
                    rhythm_thresholds = load_rhythm_thresholds()
                    combined_text = enhance_text_rhythm(
                        rng,
                        combined_text,
                        target_variance=rhythm_thresholds.get("sentence_length_variance", 0.3),
                        target_diversity=rhythm_thresholds.get("punctuation_diversity", 0.5)
                    )
            
            return combined_text
    else:
        # Fallback to original hardcoded logic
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
        
        base_clean = base_description.rstrip('. ')
        enhancement_prefix = f"{rng.choice(['House specialty', 'Signature preparation', 'Unique take'])} - " if is_unique else ""
    
    # Fallback template construction
    templates = [
        f"{base_clean}. {enhancement_prefix}{rng.choice(spice_desc).capitalize()} with {rng.choice(oil_desc)} broth.",
        f"{base_clean}. {enhancement_prefix}Features {rng.choice(spice_desc)} seasoning and {rng.choice(oil_desc)} preparation.",
        f"{base_clean}. {enhancement_prefix}{rng.choice(spice_desc).capitalize()} and {rng.choice(oil_desc)}.",
    ]
    
    combined_text = rng.choice(templates)
    
    # Apply rhythm-aware combination if we have multiple sentences
    import re
    from src.synth.rhythm_aware import combine_with_rhythm, enhance_text_rhythm
    
    sentences = [s.strip() for s in re.split(r'[.!?;]+', combined_text) if s.strip()]
    if len(sentences) >= 2:
        # Try to use combine_with_rhythm to vary sentence lengths
        components = [s.strip() for s in sentences if s.strip()]
        if len(components) >= 2:
            # Use combine_with_rhythm to create better rhythm
            rhythm_thresholds = load_rhythm_thresholds()
            combined_text = combine_with_rhythm(
                rng,
                components,
                min_variance=rhythm_thresholds.get("sentence_length_variance", 0.3),
                min_punct_diversity=rhythm_thresholds.get("punctuation_diversity", 0.5),
                max_attempts=10
            )
        else:
            # Fallback to enhance_text_rhythm if combine fails
            rhythm_thresholds = load_rhythm_thresholds()
            combined_text = enhance_text_rhythm(
                rng,
                combined_text,
                target_variance=rhythm_thresholds.get("sentence_length_variance", 0.3),
                target_diversity=rhythm_thresholds.get("punctuation_diversity", 0.5)
            )
    
    return combined_text
