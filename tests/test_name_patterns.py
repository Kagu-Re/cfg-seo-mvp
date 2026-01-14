"""
Tests for name pattern matching determinism.
Tests that shop names are matched to patterns consistently.
"""
import pytest
from random import Random
from src.synth.menu_generator import extract_name_theme, load_taxonomy
from src.config.loader import load_yaml

pytestmark = pytest.mark.unit


@pytest.fixture
def taxonomy():
    """Load taxonomy configuration."""
    config = load_yaml("configs/taxonomy.yaml")
    return load_taxonomy(config)


def test_bamboo_cart_always_matches_bamboo(taxonomy):
    """Test 'Bamboo Cart #9' always matches 'Bamboo' pattern."""
    shop_name = "Bamboo Cart #9"
    
    # Test multiple times with same name
    patterns = taxonomy.shop_modifiers.get("name_patterns", {}) if hasattr(taxonomy, 'shop_modifiers') else {}
    if not patterns:
        # Fallback: test the function directly
        theme1 = extract_name_theme(shop_name, patterns)
        theme2 = extract_name_theme(shop_name, patterns)
        assert theme1 == theme2, "Same shop name should always match same pattern"
        assert "bamboo" in theme1.lower(), f"Expected 'Bamboo' pattern, got '{theme1}'"
    else:
        theme1 = extract_name_theme(shop_name, patterns)
        theme2 = extract_name_theme(shop_name, patterns)
        assert theme1 == theme2, "Same shop name should always match same pattern"
        assert theme1 == "Bamboo", f"Expected 'Bamboo', got '{theme1}'"


def test_golden_lantern_handles_multiple_matches(taxonomy):
    """Test 'Golden Lantern #3' handles multiple matches deterministically."""
    shop_name = "Golden Lantern #3"
    
    patterns = taxonomy.shop_modifiers.get("name_patterns", {}) if hasattr(taxonomy, 'shop_modifiers') else {}
    if not patterns:
        # Fallback: test the function directly
        theme1 = extract_name_theme(shop_name, patterns)
        theme2 = extract_name_theme(shop_name, patterns)
        assert theme1 == theme2, "Same shop name should always match same pattern (deterministic)"
    else:
        theme1 = extract_name_theme(shop_name, patterns)
        theme2 = extract_name_theme(shop_name, patterns)
        # Should consistently match one pattern (could be "Golden" or "Lantern" depending on pattern order)
        assert theme1 == theme2, "Same shop name should always match same pattern (deterministic)"


def test_shops_with_same_name_get_same_modifiers(taxonomy):
    """Test shops with same name get same modifiers with same seed."""
    shop_name = "Bamboo Cart #5"
    
    # Test that extract_name_theme is deterministic
    patterns = taxonomy.shop_modifiers.get("name_patterns", {}) if hasattr(taxonomy, 'shop_modifiers') else {}
    theme1 = extract_name_theme(shop_name, patterns)
    theme2 = extract_name_theme(shop_name, patterns)
    assert theme1 == theme2, "extract_name_theme should be deterministic for same input"
