"""
Tests for Shop signature_dish validation.
Tests that signature_dish validation works correctly.
"""
import pytest
from src.schema.models import Shop, MenuItem, ShopModifiers, ShopDescriptions

pytestmark = pytest.mark.unit


def test_signature_dish_must_be_in_menu():
    """Test that signature_dish must be a name or id of an item in menu."""
    item = MenuItem(
        id="test-1",
        name="Test Dish",
        description="Test",
        protein="pork",
        noodle="rice_noodle",
        broth="pork_bone",
        price_range="$"
    )
    
    # Valid: signature_dish matches item name
    shop = Shop(
        place_id="test-1",
        name="Test Shop",
        city="Test",
        area="Test",
        price_band="$",
        service_style="counter",
        payment=["cash"],
        menu=[item],
        modifiers=ShopModifiers(),
        signature_dish="Test Dish",
        descriptions=ShopDescriptions()
    )
    assert shop.signature_dish == "Test Dish"
    
    # Valid: signature_dish matches item id
    shop2 = Shop(
        place_id="test-2",
        name="Test Shop 2",
        city="Test",
        area="Test",
        price_band="$",
        service_style="counter",
        payment=["cash"],
        menu=[item],
        modifiers=ShopModifiers(),
        signature_dish="test-1",
        descriptions=ShopDescriptions()
    )
    assert shop2.signature_dish == "test-1"
    
    # Invalid: signature_dish doesn't match any item
    with pytest.raises(ValueError, match="signature_dish.*must be a name or id"):
        Shop(
            place_id="test-3",
            name="Test Shop 3",
            city="Test",
            area="Test",
            price_band="$",
            service_style="counter",
            payment=["cash"],
            menu=[item],
            modifiers=ShopModifiers(),
            signature_dish="Invalid Dish",
            descriptions=ShopDescriptions()
        )


def test_signature_dish_none_allowed():
    """Test that signature_dish can be None."""
    item = MenuItem(
        id="test-1",
        name="Test Dish",
        description="Test",
        protein="pork",
        noodle="rice_noodle",
        broth="pork_bone",
        price_range="$"
    )
    
    shop = Shop(
        place_id="test-1",
        name="Test Shop",
        city="Test",
        area="Test",
        price_band="$",
        service_style="counter",
        payment=["cash"],
        menu=[item],
        modifiers=ShopModifiers(),
        signature_dish=None,
        descriptions=ShopDescriptions()
    )
    assert shop.signature_dish is None


def test_signature_dish_empty_menu_allowed():
    """Test that signature_dish validation handles empty menu."""
    # Empty menu with None signature_dish should be fine
    shop = Shop(
        place_id="test-1",
        name="Test Shop",
        city="Test",
        area="Test",
        price_band="$",
        service_style="counter",
        payment=["cash"],
        menu=[],
        modifiers=ShopModifiers(),
        signature_dish=None,
        descriptions=ShopDescriptions()
    )
    assert shop.signature_dish is None
    
    # Empty menu with non-None signature_dish should fail
    with pytest.raises(ValueError, match="signature_dish.*cannot be set when menu is empty"):
        Shop(
            place_id="test-2",
            name="Test Shop 2",
            city="Test",
            area="Test",
            price_band="$",
            service_style="counter",
            payment=["cash"],
            menu=[],
            modifiers=ShopModifiers(),
            signature_dish="Some Dish",
            descriptions=ShopDescriptions()
        )
