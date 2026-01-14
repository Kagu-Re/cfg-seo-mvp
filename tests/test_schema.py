from src.schema.models import TraitEstimate, MenuItem, ALLOWED_VARIATIONS
import pytest

pytestmark = pytest.mark.unit


def test_trait_estimate_bounds():
    ok = TraitEstimate(value=50, confidence=0.5)
    assert ok.value == 50

def test_menuitem_with_origin_id_and_variation_kind():
    """Test MenuItem with origin_id and variation_kind fields."""
    item = MenuItem(
        id="test-1",
        name="Test Noodle Soup",
        description="A test soup",
        protein="pork",
        noodle="rice_noodle",
        broth="pork_bone",
        price_range="$",
        origin_id="archetype_item_1",
        variation_kind="protein_swap"
    )
    assert item.origin_id == "archetype_item_1"
    assert item.variation_kind == "protein_swap"
    assert item.is_unique == False  # Default value

def test_menuitem_without_variation_kind():
    """Test MenuItem without variation_kind (common items)."""
    item = MenuItem(
        id="test-2",
        name="Common Noodle Soup",
        description="A common soup",
        protein="chicken",
        noodle="egg_noodle",
        broth="clear_chicken",
        price_range="$$",
        origin_id="archetype_item_2",
        variation_kind=None
    )
    assert item.origin_id == "archetype_item_2"
    assert item.variation_kind is None

def test_menuitem_variation_kind_validation():
    """Test that validation rejects invalid variation_kind."""
    # Valid variation_kind should work
    for valid_variation in ALLOWED_VARIATIONS:
        item = MenuItem(
            id="test-3",
            name="Test Soup",
            description="Test",
            protein="pork",
            noodle="rice_noodle",
            broth="pork_bone",
            price_range="$",
            variation_kind=valid_variation
        )
        assert item.variation_kind == valid_variation
    
    # Invalid variation_kind should raise ValueError
    with pytest.raises(ValueError, match="variation_kind must be one of"):
        MenuItem(
            id="test-4",
            name="Test Soup",
            description="Test",
            protein="pork",
            noodle="rice_noodle",
            broth="pork_bone",
            price_range="$",
            variation_kind="invalid_variation"
        )

def test_shopmodifiers_with_signature_modifiers():
    """Test ShopModifiers with signature_modifiers field."""
    from src.schema.models import ShopModifiers
    
    modifiers = ShopModifiers(
        themes=["eco-friendly"],
        specialties=["light broths"],
        signature_modifiers=["bamboo-smoked chili oil", "light herbal notes"]
    )
    assert modifiers.themes == ["eco-friendly"]
    assert modifiers.specialties == ["light broths"]
    assert modifiers.signature_modifiers == ["bamboo-smoked chili oil", "light herbal notes"]
    assert len(modifiers.signature_modifiers) == 2

def test_shopmodifiers_serialization():
    """Test ShopModifiers serialization/deserialization."""
    from src.schema.models import ShopModifiers
    import json
    
    modifiers = ShopModifiers(
        themes=["modern"],
        specialties=["quick service"],
        signature_modifiers=["neon-lit counter"]
    )
    
    # Serialize to dict
    data = modifiers.model_dump()
    assert "themes" in data
    assert "specialties" in data
    assert "signature_modifiers" in data
    assert data["signature_modifiers"] == ["neon-lit counter"]
    
    # Deserialize from dict
    modifiers2 = ShopModifiers(**data)
    assert modifiers2.themes == modifiers.themes
    assert modifiers2.specialties == modifiers.specialties
    assert modifiers2.signature_modifiers == modifiers.signature_modifiers
    
    # JSON serialization
    json_str = modifiers.model_dump_json()
    modifiers3 = ShopModifiers.model_validate_json(json_str)
    assert modifiers3.signature_modifiers == modifiers.signature_modifiers
