"""
Tests for persona-aware language selection in descriptions.
"""
from __future__ import annotations
import pytest
from random import Random
from src.config.loader import load_yaml
from src.schema.models import Persona, Shop, ShopModifiers, ShopDescriptions
from src.synth.descriptions import generate_shop_descriptions

pytestmark = [pytest.mark.persona, pytest.mark.unit]


def test_persona_language_style_loaded():
    """Test that personas have language_style sections."""
    personas_config = load_yaml("configs/personas.yaml")
    personas = personas_config.get("personas", [])
    
    for persona_dict in personas:
        persona = Persona(**persona_dict)
        assert hasattr(persona, 'keyword_theme'), f"Persona {persona.id} missing keyword_theme"
        
        # Check language_style exists in raw config
        assert "language_style" in persona_dict, f"Persona {persona.id} missing language_style in config"
        lang_style = persona_dict["language_style"]
        assert "preferred_adjectives" in lang_style
        assert "emphasis_phrases" in lang_style
        assert "tone" in lang_style


def test_persona_language_style_structure():
    """Test that persona language_style has correct structure."""
    personas_config = load_yaml("configs/personas.yaml")
    personas = personas_config.get("personas", [])
    
    for persona_dict in personas:
        lang_style = persona_dict.get("language_style", {})
        assert isinstance(lang_style.get("preferred_adjectives", []), list)
        assert isinstance(lang_style.get("emphasis_phrases", []), list)
        assert isinstance(lang_style.get("tone", ""), str)
        assert len(lang_style.get("preferred_adjectives", [])) > 0
        assert len(lang_style.get("emphasis_phrases", [])) > 0
        assert len(lang_style.get("tone", "")) > 0


def test_persona_aware_description_generation():
    """Test that persona parameter is accepted by generate_shop_descriptions."""
    rng = Random(42)
    
    # Load configs
    taxonomy_config = load_yaml("configs/taxonomy.yaml")
    description_taxonomy = taxonomy_config.get("shop_descriptions", {})
    sentence_patterns = load_yaml("configs/sentence_patterns.yaml")
    
    # Load persona
    personas_config = load_yaml("configs/personas.yaml")
    persona_dict = personas_config["personas"][0]  # nomad_focus
    persona = Persona(**persona_dict)
    
    # Create minimal shop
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
    
    # Generate descriptions with persona (should not error)
    descriptions = generate_shop_descriptions(
        rng, shop, shop.modifiers, description_taxonomy,
        sentence_patterns=sentence_patterns, persona=persona_dict  # Pass as dict
    )
    
    assert descriptions is not None
    assert descriptions.front is not None
    
    # Note: Currently persona-aware language selection is infrastructure only
    # Future enhancement would actually use preferred_adjectives in generation


def test_all_personas_have_distinct_language_styles():
    """Test that each persona has distinct language preferences."""
    personas_config = load_yaml("configs/personas.yaml")
    personas = personas_config.get("personas", [])
    
    language_styles = {}
    for persona_dict in personas:
        persona_id = persona_dict.get("id")
        lang_style = persona_dict.get("language_style", {})
        language_styles[persona_id] = {
            "adjectives": set(lang_style.get("preferred_adjectives", [])),
            "phrases": set(lang_style.get("emphasis_phrases", [])),
            "tone": lang_style.get("tone", "")
        }
    
    # Verify all personas have language styles
    assert len(language_styles) == 4, f"Expected 4 personas, found {len(language_styles)}"
    
    # Verify each persona has unique tone
    tones = [style["tone"] for style in language_styles.values()]
    assert len(tones) == len(set(tones)), "Personas should have distinct tones"
    
    # Verify nomad_focus has work-related language
    nomad = language_styles.get("nomad_focus", {})
    nomad_phrases = nomad.get("phrases", set())
    assert any("work" in phrase.lower() or "quiet" in phrase.lower() for phrase in nomad_phrases), \
        "nomad_focus should emphasize work/quiet language"
    
    # Verify athlete_recovery has health-related language
    athlete = language_styles.get("athlete_recovery", {})
    athlete_phrases = athlete.get("phrases", set())
    assert any("workout" in phrase.lower() or "recovery" in phrase.lower() or "protein" in phrase.lower() for phrase in athlete_phrases), \
        "athlete_recovery should emphasize health/recovery language"
