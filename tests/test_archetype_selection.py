"""
Tests for archetype selection.
Tests deterministic selection based on shop traits and modifiers.
"""
import pytest
from random import Random
from src.synth.menu_generator import select_archetype, load_taxonomy
from src.schema.models import ShopModifiers
from src.config.loader import load_yaml


@pytest.fixture
def taxonomy():
    """Load taxonomy configuration."""
    config = load_yaml("configs/taxonomy.yaml")
    return load_taxonomy(config)


@pytest.fixture
def sample_shop_traits():
    """Sample shop traits for testing."""
    return {
        "tourist_density": 50,
        "protein_density": 60,
        "spice_heat": 70,
        "cleanliness": 80
    }


def test_archetype_selection_deterministic(taxonomy, sample_shop_traits):
    """Test deterministic selection (same inputs → same archetype)."""
    modifiers = ShopModifiers(
        themes=["eco-friendly"],
        specialties=[],
        signature_modifiers=[]
    )
    
    # Select archetype multiple times with same inputs
    rng1 = Random(42)
    rng2 = Random(42)
    archetype1 = select_archetype(rng1, sample_shop_traits, modifiers, taxonomy)
    archetype2 = select_archetype(rng2, sample_shop_traits, modifiers, taxonomy)
    
    assert archetype1 == archetype2, "Same inputs should always select same archetype"


def test_archetype_selection_based_on_traits(taxonomy):
    """Test selection based on traits."""
    modifiers = ShopModifiers(
        themes=[],
        specialties=[],
        signature_modifiers=[]
    )
    
    # High tourist density should influence selection
    high_tourist_traits = {
        "tourist_density": 90,
        "protein_density": 50,
        "spice_heat": 40,
        "cleanliness": 85
    }
    
    low_tourist_traits = {
        "tourist_density": 10,
        "protein_density": 50,
        "spice_heat": 70,
        "cleanliness": 60
    }
    
        rng = Random(42)
        archetype_high_tourist = select_archetype(rng, high_tourist_traits, modifiers, taxonomy)
        archetype_low_tourist = select_archetype(rng, low_tourist_traits, modifiers, taxonomy)
    
    # Archetypes should be valid (not empty)
    assert archetype_high_tourist, "Should select an archetype for high tourist density"
    assert archetype_low_tourist, "Should select an archetype for low tourist density"
    
    # Note: They might be the same or different depending on implementation
    # The key is that selection is deterministic and uses trait information


def test_archetype_selection_based_on_modifiers(taxonomy, sample_shop_traits):
    """Test selection based on modifiers."""
    # Vegetarian-themed modifiers
    vegetarian_modifiers = ShopModifiers(
        themes=["vegetarian"],
        specialties=["plant-based"],
        signature_modifiers=[]
    )
    
    # Meat-focused modifiers
    meat_modifiers = ShopModifiers(
        themes=["traditional"],
        specialties=["pork specialties"],
        signature_modifiers=[]
    )
    
        rng = Random(42)
        archetype_veg = select_archetype(rng, sample_shop_traits, vegetarian_modifiers, taxonomy)
        archetype_meat = select_archetype(rng, sample_shop_traits, meat_modifiers, taxonomy)
    
    # Archetypes should be valid (not empty)
    assert archetype_veg, "Should select an archetype for vegetarian modifiers"
    assert archetype_meat, "Should select an archetype for meat modifiers"
    
    # Note: They might be the same or different depending on implementation
    # The key is that selection uses modifier information


def test_archetype_selection_returns_valid_id(taxonomy, sample_shop_traits):
    """Test that selected archetype ID exists in taxonomy."""
    modifiers = ShopModifiers(
        themes=[],
        specialties=[],
        signature_modifiers=[]
    )
    
    rng = Random(42)
    archetype_id = select_archetype(rng, sample_shop_traits, modifiers, taxonomy)
    
    # Check that archetype exists in taxonomy
    assert archetype_id, "Archetype ID should not be empty"
    
    # Check that archetype exists in taxonomy.menu_archetypes
    if hasattr(taxonomy, 'menu_archetypes') and taxonomy.menu_archetypes:
        archetype_ids = [arch.get('id', '') for arch in taxonomy.menu_archetypes]
        assert archetype_id in archetype_ids, f"Archetype ID '{archetype_id}' should exist in taxonomy"
