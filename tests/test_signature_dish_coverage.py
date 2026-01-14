"""
Tests for signature dish coverage across shops.
Tests that signature_dish selection meets coverage requirements.
"""
import pytest
from src.synth.generate import generate_shops
from src.config.loader import load_yaml

pytestmark = [pytest.mark.unit, pytest.mark.slow]


def test_signature_dish_coverage():
    """Test that ≥95% shops have signature_dish."""
    config = load_yaml("configs/site.yaml")
    city = config['site']['city']
    areas = config['generation']['areas']
    shops = generate_shops(city, areas, 200, 42)
    
    shops_with_signature = sum(1 for s in shops if s.signature_dish)
    coverage_pct = shops_with_signature / len(shops) * 100
    
    assert coverage_pct >= 95.0, \
        f"Signature dish coverage is {coverage_pct:.1f}%, expected ≥95%"


def test_signature_dish_exists_in_menu_for_all_shops():
    """Test that all signature_dish values exist in menu items."""
    config = load_yaml("configs/site.yaml")
    city = config['site']['city']
    areas = config['generation']['areas']
    shops = generate_shops(city, areas, 200, 42)
    
    invalid_shops = []
    for shop in shops:
        if shop.signature_dish and shop.menu:
            menu_names = [item.name for item in shop.menu]
            menu_ids = [item.id for item in shop.menu]
            if shop.signature_dish not in menu_names and shop.signature_dish not in menu_ids:
                invalid_shops.append(shop)
    
    assert len(invalid_shops) == 0, \
        f"{len(invalid_shops)} shops have signature_dish not in menu. " \
        f"First invalid: {invalid_shops[0].name if invalid_shops else 'None'} - {invalid_shops[0].signature_dish if invalid_shops else 'None'}"


def test_signature_dish_prefers_unique_items():
    """Test that signature_dish prefers unique items when available."""
    config = load_yaml("configs/site.yaml")
    city = config['site']['city']
    areas = config['generation']['areas']
    shops = generate_shops(city, areas, 200, 42)
    
    shops_with_unique = [s for s in shops if any(item.is_unique for item in s.menu)]
    shops_with_unique_signature = [
        s for s in shops_with_unique 
        if s.signature_dish and any(
            item.is_unique and (item.name == s.signature_dish or item.id == s.signature_dish)
            for item in s.menu
        )
    ]
    
    preference_pct = len(shops_with_unique_signature) / len(shops_with_unique) * 100 if shops_with_unique else 0
    
    # Note: This is a soft requirement - we prefer unique items but don't enforce 100%
    # Most shops with unique items should have a unique item as signature
    assert preference_pct >= 70.0, \
        f"Only {preference_pct:.1f}% of shops with unique items have unique signature, expected ≥70%"
