"""
Tests for taxonomy validator.
"""
import pytest
from pathlib import Path
from src.schema.validate_taxonomy import validate_taxonomy
from src.config.loader import load_yaml

pytestmark = [pytest.mark.config, pytest.mark.unit]


def test_valid_taxonomy_passes():
    """Test that a valid taxonomy configuration passes validation."""
    config_path = Path("configs/taxonomy.yaml")
    config = load_yaml(str(config_path))
    is_valid, errors = validate_taxonomy(config)
    
    assert is_valid, f"Taxonomy validation failed with errors: {errors}"
    assert len(errors) == 0


def test_duplicate_protein_ids_fail():
    """Test that duplicate protein IDs fail validation."""
    config = {
        "proteins": {
            "categories": [
                {"id": "pork", "label": "Pork", "common": True, "variants": []},
                {"id": "pork", "label": "Pork Duplicate", "common": True, "variants": []},  # Duplicate
            ]
        },
        "noodles": {"categories": []},
        "broths": {"base_types": []},
    }
    
    is_valid, errors = validate_taxonomy(config)
    assert not is_valid
    assert any("Duplicate protein ID: pork" in error for error in errors)


def test_empty_categories_fail():
    """Test that empty categories fail validation."""
    config = {
        "proteins": {"categories": []},  # Empty
        "noodles": {"categories": []},  # Empty
        "broths": {"base_types": []},  # Empty
    }
    
    is_valid, errors = validate_taxonomy(config)
    assert not is_valid
    assert any("proteins.categories is empty" in error for error in errors)
    assert any("noodles.categories is empty" in error for error in errors)
    assert any("broths.base_types is empty" in error for error in errors)


def test_invalid_menu_structure_sums_fail():
    """Test that invalid menu_structure sums fail validation."""
    config = {
        "proteins": {"categories": [{"id": "pork", "label": "Pork", "common": True}]},
        "noodles": {"categories": [{"id": "rice", "label": "Rice", "common": True}]},
        "broths": {"base_types": [{"id": "clear", "label": "Clear", "common": True}]},
        "menu_structure": {
            "common_items": 8,
            "unique_items": 2,
            "total_items": 9  # Should be 10 (8+2)
        },
    }
    
    is_valid, errors = validate_taxonomy(config)
    assert not is_valid
    assert any("menu_structure sum invalid" in error for error in errors)


def test_invalid_variation_types_fail():
    """Test that invalid variation types fail validation."""
    config = {
        "proteins": {"categories": [{"id": "pork", "label": "Pork", "common": True}]},
        "noodles": {"categories": [{"id": "rice", "label": "Rice", "common": True}]},
        "broths": {"base_types": [{"id": "clear", "label": "Clear", "common": True}]},
        "menu_archetypes": [
            {
                "id": "test_archetype",
                "label": "Test",
                "common_items": [
                    {
                        "item_id": "test_item",
                        "base_name": "Test Item",
                        "default_protein": "pork",
                        "default_noodle": "rice",
                        "default_broth": "clear",
                        "allowed_variations": ["invalid_variation"]  # Invalid
                    }
                ]
            }
        ],
    }
    
    is_valid, errors = validate_taxonomy(config)
    assert not is_valid
    assert any("invalid variation" in error.lower() for error in errors)


def test_invalid_archetype_references_fail():
    """Test that archetype references to invalid proteins/noodles/broths fail."""
    config = {
        "proteins": {"categories": [{"id": "pork", "label": "Pork", "common": True}]},
        "noodles": {"categories": [{"id": "rice", "label": "Rice", "common": True}]},
        "broths": {"base_types": [{"id": "clear", "label": "Clear", "common": True}]},
        "menu_archetypes": [
            {
                "id": "test_archetype",
                "label": "Test",
                "common_items": [
                    {
                        "item_id": "test_item",
                        "base_name": "Test Item",
                        "default_protein": "invalid_protein",  # Invalid
                        "default_noodle": "rice",
                        "default_broth": "clear",
                        "allowed_variations": ["protein_swap"]
                    }
                ]
            }
        ],
    }
    
    is_valid, errors = validate_taxonomy(config)
    assert not is_valid
    assert any("references invalid protein" in error for error in errors)
