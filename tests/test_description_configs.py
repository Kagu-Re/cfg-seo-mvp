"""
Tests for config-based description generation.
"""
from __future__ import annotations
import pytest
from random import Random
from src.config.loader import load_yaml
from src.config.description_loaders import (
    load_phrase_templates,
    load_sentence_patterns,
    validate_phrase_templates,
    validate_sentence_patterns,
    validate_placeholder_syntax
)
from src.synth.descriptions import (
    _substitute_placeholders,
    enhance_menu_item_description,
    generate_shop_descriptions
)
from src.synth.menu_generator import (
    _generate_common_description,
    _generate_unique_description
)
from src.schema.models import Shop, ShopModifiers, ShopDescriptions

pytestmark = [pytest.mark.config, pytest.mark.unit]


def test_placeholder_substitution_simple():
    """Test simple {{var}} substitution."""
    pattern = "Hello {{name}}, welcome to {{place}}"
    context = {"name": "World", "place": "Chiang Mai"}
    result = _substitute_placeholders(pattern, context)
    assert result == "Hello World, welcome to Chiang Mai"


def test_placeholder_substitution_with_filters():
    """Test {{var|filter}} substitution."""
    pattern = "{{name|title}} in {{place|capitalize}}"
    context = {"name": "noodle shop", "place": "OLD CITY"}
    result = _substitute_placeholders(pattern, context)
    assert result == "Noodle Shop in Old city"


def test_placeholder_substitution_missing_var():
    """Test missing variable handling."""
    pattern = "Hello {{name}}, welcome to {{place}}"
    context = {"name": "World"}
    result = _substitute_placeholders(pattern, context)
    assert result == "Hello World, welcome to "


def test_placeholder_validate_syntax():
    """Test placeholder syntax validation."""
    assert validate_placeholder_syntax("{{var}}") == True
    assert validate_placeholder_syntax("{{var|title}}") == True
    assert validate_placeholder_syntax("{{var|invalid_filter}}") == False


def test_phrase_templates_load():
    """Test phrase_templates.yaml loads correctly."""
    templates = load_phrase_templates()
    assert templates is not None
    assert "spice_levels" in templates
    assert "oiliness_levels" in templates
    assert "menu_item_templates" in templates
    assert "preparation_styles" in templates
    assert "persona_tones" in templates


def test_sentence_patterns_load():
    """Test sentence_patterns.yaml loads correctly."""
    patterns = load_sentence_patterns()
    assert patterns is not None
    assert "menu_item_patterns" in patterns
    assert "shop_description_patterns" in patterns
    assert "transitions" in patterns


def test_phrase_templates_structure():
    """Test phrase_templates structure validation."""
    templates = load_phrase_templates()
    assert templates is not None
    assert validate_phrase_templates(templates)
    
    # Check spice_levels has all required levels
    spice_levels = templates.get("spice_levels", {})
    required_levels = ["high", "medium_high", "medium", "low_medium", "low"]
    for level in required_levels:
        assert level in spice_levels
        assert "adjectives" in spice_levels[level]
        assert len(spice_levels[level]["adjectives"]) > 0


def test_sentence_patterns_structure():
    """Test sentence_patterns structure validation."""
    patterns = load_sentence_patterns()
    assert patterns is not None
    assert validate_sentence_patterns(patterns)
    
    # Check menu_item_patterns has base_description
    menu_patterns = patterns.get("menu_item_patterns", {})
    assert "base_description" in menu_patterns
    base_patterns = menu_patterns["base_description"].get("patterns", [])
    assert len(base_patterns) > 0
    
    # Validate placeholder syntax in patterns
    for pattern in base_patterns:
        assert validate_placeholder_syntax(pattern)


def test_menu_item_description_uses_configs():
    """Test that menu item descriptions use configs."""
    rng = Random(42)
    
    # Load configs
    phrase_templates = load_phrase_templates()
    sentence_patterns = load_sentence_patterns()
    
    # Load taxonomy for descriptive phrases
    taxonomy_config = load_yaml("configs/taxonomy.yaml")
    from src.synth.menu_generator import load_taxonomy
    taxonomy = load_taxonomy(taxonomy_config)
    
    # Generate description
    description = _generate_common_description(
        rng, "pork", "rice_noodle", "clear_chicken",
        sentence_patterns=sentence_patterns,
        taxonomy=taxonomy
    )
    
    assert description is not None
    assert len(description) > 0
    assert "pork" in description.lower() or "rice" in description.lower()
    
    # Enhance with phrase templates
    shop_traits = {"spice_heat": 75, "oiliness": 60}
    enhanced = enhance_menu_item_description(
        rng, description, "pork", "rice_noodle", "clear_chicken",
        shop_traits, is_unique=False, phrase_templates=phrase_templates
    )
    
    assert enhanced is not None
    assert len(enhanced) >= len(description)


def test_deterministic_generation():
    """Test that generation is deterministic with same seed."""
    seed = 12345
    rng1 = Random(seed)
    rng2 = Random(seed)
    
    phrase_templates = load_phrase_templates()
    sentence_patterns = load_sentence_patterns()
    taxonomy_config = load_yaml("configs/taxonomy.yaml")
    from src.synth.menu_generator import load_taxonomy
    taxonomy = load_taxonomy(taxonomy_config)
    
    # Generate same description twice
    desc1 = _generate_common_description(
        rng1, "beef", "egg_noodle", "pork_bone",
        sentence_patterns=sentence_patterns,
        taxonomy=taxonomy
    )
    desc2 = _generate_common_description(
        rng2, "beef", "egg_noodle", "pork_bone",
        sentence_patterns=sentence_patterns,
        taxonomy=taxonomy
    )
    
    assert desc1 == desc2


def test_taxonomy_descriptive_attributes():
    """Test that taxonomy has descriptive attributes."""
    taxonomy_config = load_yaml("configs/taxonomy.yaml")
    
    # Check proteins have descriptive_adjectives
    proteins = taxonomy_config.get("proteins", {}).get("categories", [])
    for protein in proteins:
        assert "descriptive_adjectives" in protein
        assert len(protein["descriptive_adjectives"]) > 0
        assert "preparation_verbs" in protein
        assert len(protein["preparation_verbs"]) > 0
    
    # Check noodles have descriptive_adjectives
    noodles = taxonomy_config.get("noodles", {}).get("categories", [])
    for noodle in noodles:
        assert "descriptive_adjectives" in noodle
        assert len(noodle["descriptive_adjectives"]) > 0
    
    # Check broths have descriptive_phrases
    broths = taxonomy_config.get("broths", {}).get("base_types", [])
    for broth in broths:
        assert "descriptive_phrases" in broth
        assert len(broth["descriptive_phrases"]) > 0
        assert "flavor_profile" in broth
        assert len(broth["flavor_profile"]) > 0


def test_personas_have_language_style():
    """Test that all personas have language_style sections."""
    personas_config = load_yaml("configs/personas.yaml")
    personas = personas_config.get("personas", [])
    
    assert len(personas) > 0
    for persona in personas:
        assert "language_style" in persona
        lang_style = persona["language_style"]
        assert "preferred_adjectives" in lang_style
        assert "emphasis_phrases" in lang_style
        assert "tone" in lang_style
        assert len(lang_style["preferred_adjectives"]) > 0


def test_shop_descriptions_use_patterns():
    """Test that shop descriptions use sentence patterns."""
    rng = Random(42)
    
    # Load configs
    sentence_patterns = load_sentence_patterns()
    taxonomy_config = load_yaml("configs/taxonomy.yaml")
    description_taxonomy = taxonomy_config.get("shop_descriptions", {})
    
    # Create minimal shop
    from src.schema.models import Shop, ShopModifiers, ShopDescriptions
    shop = Shop(
        place_id="TEST-001",
        name="Test Shop",
        city="Chiang Mai",
        area="Old City",
        price_band="$",
        service_style="casual",
        payment=["cash"],
        open_hours={"monday": "09:00-17:00"},
        truth_traits={"cleanliness": 70, "tourist_density": 50, "noise_level": 30, "speed_service": 60, "seat_comfort": 50},
        traits={},
        truth_notes="",
        menu=[],
        modifiers=ShopModifiers(themes=[], specialties=[], signature_modifiers=[], unique_traits={}),
        signature_dish=None,
        descriptions=ShopDescriptions()
    )
    
    # Generate descriptions with patterns
    descriptions = generate_shop_descriptions(
        rng, shop, shop.modifiers, description_taxonomy,
        sentence_patterns=sentence_patterns
    )
    
    assert descriptions is not None
    assert descriptions.front is not None
    assert len(descriptions.front) > 0 or len(descriptions.interior) > 0
