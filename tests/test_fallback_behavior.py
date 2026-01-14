"""
Tests for fallback behavior when configs are missing or invalid.
"""
from __future__ import annotations
import pytest
from pathlib import Path
import tempfile
import shutil
from random import Random
from src.synth.descriptions import (
    enhance_menu_item_description,
    generate_shop_descriptions
)
from src.synth.menu_generator import _generate_common_description
from src.schema.models import Shop, ShopModifiers, ShopDescriptions
from src.config.description_loaders import load_phrase_templates, load_sentence_patterns

pytestmark = [pytest.mark.config, pytest.mark.unit]


def test_menu_description_fallback_without_phrase_templates():
    """Test that menu descriptions work without phrase_templates config."""
    rng = Random(42)
    
    # Generate description without phrase_templates (should use fallback)
    shop_traits = {"spice_heat": 75, "oiliness": 60}
    base_desc = "Pork rice noodle soup in clear chicken broth"
    
    enhanced = enhance_menu_item_description(
        rng, base_desc, "pork", "rice_noodle", "clear_chicken",
        shop_traits, is_unique=False, phrase_templates=None
    )
    
    # Should still generate a description (using fallback hardcoded values)
    assert enhanced is not None
    assert len(enhanced) > 0
    assert "pork" in enhanced.lower() or base_desc.lower() in enhanced.lower()


def test_menu_description_fallback_without_sentence_patterns():
    """Test that menu descriptions work without sentence_patterns config."""
    rng = Random(42)
    
    # Generate description without sentence_patterns (should use fallback)
    description = _generate_common_description(
        rng, "pork", "rice_noodle", "clear_chicken",
        sentence_patterns=None,
        taxonomy=None
    )
    
    # Should still generate a description (using fallback templates)
    assert description is not None
    assert len(description) > 0


def test_shop_description_fallback_without_configs():
    """Test that shop descriptions work without configs."""
    rng = Random(42)
    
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
    
    # Generate descriptions without sentence_patterns (should use fallback)
    descriptions = generate_shop_descriptions(
        rng, shop, shop.modifiers, description_taxonomy=None,
        sentence_patterns=None, persona=None
    )
    
    # Should still generate descriptions (using fallback template-based generation)
    assert descriptions is not None
    assert isinstance(descriptions, ShopDescriptions)


def test_config_loader_handles_missing_file():
    """Test that config loaders handle missing files gracefully."""
    # Try to load non-existent file
    result = load_phrase_templates("configs/nonexistent.yaml")
    assert result is None  # Should return None, not raise exception
    
    result = load_sentence_patterns("configs/nonexistent.yaml")
    assert result is None  # Should return None, not raise exception


def test_validation_handles_invalid_structure():
    """Test that validation functions handle invalid structures gracefully."""
    from src.config.description_loaders import validate_phrase_templates, validate_sentence_patterns
    
    # Test with invalid structure
    invalid_config = {"spice_levels": {}}  # Missing required levels
    result = validate_phrase_templates(invalid_config)
    assert result is False  # Should return False, not raise exception
    
    invalid_patterns = {"menu_item_patterns": {}}  # Missing patterns
    result = validate_sentence_patterns(invalid_patterns)
    # Should return False or handle gracefully
    assert isinstance(result, bool)


def test_pipeline_graceful_degradation():
    """Test that pipeline handles missing configs with graceful degradation."""
    # This is more of an integration test concept
    # The pipeline should:
    # 1. Try to load configs
    # 2. Print warnings if configs are missing
    # 3. Fall back to hardcoded generation
    # 4. Still produce output
    
    # Verify that config loaders don't crash on missing files
    phrase_templates = load_phrase_templates("configs/nonexistent_phrase_templates.yaml")
    sentence_patterns = load_sentence_patterns("configs/nonexistent_sentence_patterns.yaml")
    
    assert phrase_templates is None
    assert sentence_patterns is None
    
    # Pipeline should still work (tested separately in integration tests)
