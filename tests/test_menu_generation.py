"""
Tests for menu generation system.
Tests the 80/20 archetype-based menu generation.
"""
import pytest
from random import Random
from src.synth.menu_generator import (
    generate_shop_menu,
    select_signature_dish,
    load_taxonomy
)
from src.schema.models import ShopModifiers, MenuItem
from src.config.loader import load_yaml

pytestmark = pytest.mark.unit


@pytest.fixture
def taxonomy():
    """Load taxonomy configuration."""
    config = load_yaml("configs/taxonomy.yaml")
    return load_taxonomy(config)


@pytest.fixture
def sample_shop_modifiers():
    """Sample shop modifiers for testing."""
    return ShopModifiers(
        themes=["eco-friendly"],
        specialties=[],
        signature_modifiers=["bamboo-smoked chili oil"]
    )


@pytest.fixture
def sample_shop_traits():
    """Sample shop traits for testing."""
    return {
        "tourist_density": 50,
        "protein_density": 60,
        "spice_heat": 70,
        "cleanliness": 80
    }


def test_menu_structure_total_items(taxonomy, sample_shop_modifiers, sample_shop_traits):
    """Test that menu has expected total items from config."""
    rng = Random(42)
    menu, signature = generate_shop_menu(
        rng, taxonomy, "Bamboo Cart #1", "$",
        sample_shop_modifiers, sample_shop_traits
    )
    
    menu_config = taxonomy.menu_structure or {
        "total_items": 10,
        "common_items": 8,
        "unique_items": 2
    }
    expected_total = menu_config.get("total_items", 10)
    
    # Allow ±1 for rounding
    assert len(menu) == expected_total or len(menu) == expected_total - 1 or len(menu) == expected_total + 1, \
        f"Menu has {len(menu)} items, expected {expected_total} (±1)"


def test_menu_structure_unique_count(taxonomy, sample_shop_modifiers, sample_shop_traits):
    """Test that menu has expected unique items count."""
    rng = Random(42)
    menu, signature = generate_shop_menu(
        rng, taxonomy, "Bamboo Cart #1", "$",
        sample_shop_modifiers, sample_shop_traits
    )
    
    menu_config = taxonomy.menu_structure or {
        "common_items": 8,
        "unique_items": 2
    }
    expected_unique = menu_config.get("unique_items", 2)
    actual_unique = sum(1 for item in menu if item.is_unique)
    
    # Allow ±1 for rounding
    assert actual_unique == expected_unique or actual_unique == expected_unique - 1 or actual_unique == expected_unique + 1, \
        f"Menu has {actual_unique} unique items, expected {expected_unique} (±1)"


def test_all_items_have_origin_id(taxonomy, sample_shop_modifiers, sample_shop_traits):
    """Test that all menu items have origin_id set."""
    rng = Random(42)
    menu, signature = generate_shop_menu(
        rng, taxonomy, "Bamboo Cart #1", "$",
        sample_shop_modifiers, sample_shop_traits
    )
    
    for item in menu:
        assert item.origin_id, f"Item {item.id} missing origin_id"


def test_unique_items_have_variation_kind(taxonomy, sample_shop_modifiers, sample_shop_traits):
    """Test that all unique items have variation_kind set."""
    rng = Random(42)
    menu, signature = generate_shop_menu(
        rng, taxonomy, "Bamboo Cart #1", "$",
        sample_shop_modifiers, sample_shop_traits
    )
    
    unique_items = [item for item in menu if item.is_unique]
    for item in unique_items:
        assert item.variation_kind is not None, \
            f"Unique item {item.id} missing variation_kind"


def test_common_items_have_no_variation_kind(taxonomy, sample_shop_modifiers, sample_shop_traits):
    """Test that common items have variation_kind=None."""
    rng = Random(42)
    menu, signature = generate_shop_menu(
        rng, taxonomy, "Bamboo Cart #1", "$",
        sample_shop_modifiers, sample_shop_traits
    )
    
    common_items = [item for item in menu if not item.is_unique]
    for item in common_items:
        assert item.variation_kind is None, \
            f"Common item {item.id} should have variation_kind=None, got {item.variation_kind}"


def test_menu_generation_deterministic(taxonomy, sample_shop_modifiers, sample_shop_traits):
    """Test that menu generation is deterministic with same seed."""
    rng1 = Random(42)
    rng2 = Random(42)
    
    menu1, sig1 = generate_shop_menu(
        rng1, taxonomy, "Bamboo Cart #1", "$",
        sample_shop_modifiers, sample_shop_traits
    )
    
    menu2, sig2 = generate_shop_menu(
        rng2, taxonomy, "Bamboo Cart #1", "$",
        sample_shop_modifiers, sample_shop_traits
    )
    
    # Menus should be identical (same IDs, names, unique flags)
    assert len(menu1) == len(menu2), "Menu lengths differ"
    
    for item1, item2 in zip(menu1, menu2):
        assert item1.id == item2.id, f"Item IDs differ: {item1.id} != {item2.id}"
        assert item1.name == item2.name, f"Item names differ: {item1.name} != {item2.name}"
        assert item1.is_unique == item2.is_unique, f"Unique flags differ for {item1.id}"
        assert item1.origin_id == item2.origin_id, f"Origin IDs differ for {item1.id}"
    
    assert sig1 == sig2, "Signatures differ"


def test_signature_dish_exists_in_menu(taxonomy, sample_shop_modifiers, sample_shop_traits):
    """Test that signature dish exists in menu items."""
    rng = Random(42)
    menu, signature = generate_shop_menu(
        rng, taxonomy, "Bamboo Cart #1", "$",
        sample_shop_modifiers, sample_shop_traits
    )
    
    assert signature is not None, "Signature dish should not be None"
    assert signature in [item.name for item in menu], \
        f"Signature dish '{signature}' not found in menu"


def test_signature_dish_prefers_unique(taxonomy, sample_shop_modifiers, sample_shop_traits):
    """Test that signature dish prefers unique items."""
    rng = Random(42)
    menu, signature = generate_shop_menu(
        rng, taxonomy, "Bamboo Cart #1", "$",
        sample_shop_modifiers, sample_shop_traits
    )
    
    unique_items = [item for item in menu if item.is_unique]
    if unique_items:
        # If there are unique items, signature should be from one of them
        unique_names = [item.name for item in unique_items]
        assert signature in unique_names, \
            f"Signature '{signature}' should be from unique items, but unique items are: {unique_names}"


def test_select_signature_dish_prefers_unique():
    """Test select_signature_dish() prefers unique items."""
    from src.schema.models import ALLOWED_VARIATIONS
    
    rng = Random(42)
    
    # Create menu with both common and unique items
    menu = [
        MenuItem(
            id="common-1",
            name="Common Item 1",
            description="Common",
            protein="pork",
            noodle="rice_noodle",
            broth="pork_bone",
            price_range="$",
            is_unique=False
        ),
        MenuItem(
            id="unique-1",
            name="Unique Item 1",
            description="Unique",
            protein="beef",
            noodle="egg",
            broth="clear_chicken",
            price_range="$",
            is_unique=True,
            variation_kind="protein_swap"
        ),
        MenuItem(
            id="common-2",
            name="Common Item 2",
            description="Common",
            protein="chicken",
            noodle="wheat",
            broth="tom_yum",
            price_range="$$",
            is_unique=False
        ),
    ]
    
    signature = select_signature_dish(rng, menu)
    
    assert signature == "Unique Item 1", \
        f"Signature should prefer unique item, got '{signature}'"


def test_select_signature_dish_fallback_to_common():
    """Test select_signature_dish() falls back to common items if no unique."""
    rng = Random(42)
    
    # Create menu with only common items
    menu = [
        MenuItem(
            id="common-1",
            name="Common Item 1",
            description="Common",
            protein="pork",
            noodle="rice_noodle",
            broth="pork_bone",
            price_range="$",
            is_unique=False
        ),
        MenuItem(
            id="common-2",
            name="Common Item 2",
            description="Common",
            protein="beef",
            noodle="egg",
            broth="clear_chicken",
            price_range="$",
            is_unique=False
        ),
    ]
    
    signature = select_signature_dish(rng, menu)
    
    assert signature == "Common Item 1", \
        f"Signature should be first common item, got '{signature}'"


def test_select_signature_dish_empty_menu():
    """Test select_signature_dish() returns None for empty menu."""
    rng = Random(42)
    signature = select_signature_dish(rng, [])
    
    assert signature is None, "Signature should be None for empty menu"
