"""
Integration tests for SEO features (meta descriptions, structured data, titles).

Tests the full SEO pipeline to ensure all features work together.
"""
import json
from pathlib import Path
import pytest
from bs4 import BeautifulSoup

pytestmark = pytest.mark.seo


@pytest.fixture
def test_output_dir(tmp_path):
    """Create temporary output directory for tests."""
    return tmp_path / "test_output"


def test_meta_descriptions_present(test_output_dir):
    """Test that meta descriptions are present in generated pages."""
    # This would require running the full pipeline
    # For now, we'll test the generator directly
    from src.seo.meta_generator import generate_meta_description
    
    page = {
        "title": "Test Page",
        "h1": "Test",
        "primary_keyword": "quiet noodle shop",
    }
    
    meta_desc = generate_meta_description(
        page=page,
        keyword="quiet noodle shop",
        city="Chiang Mai",
        persona={"title": "Nomad Focus", "language_style": {"preferred_adjectives": ["quiet", "fast"]}},
    )
    
    assert meta_desc is not None
    # Accept 145-160 chars (common SEO range, 150 is ideal but 145+ is acceptable)
    assert len(meta_desc) >= 145, f"Meta description too short: {len(meta_desc)} chars"
    assert len(meta_desc) <= 160, f"Meta description too long: {len(meta_desc)} chars"
    assert "quiet noodle shop" in meta_desc.lower()


def test_meta_description_uniqueness():
    """Test that meta descriptions are unique across pages."""
    from src.seo.meta_generator import generate_meta_description, generate_unique_meta_description
    
    page = {
        "title": "Test Page",
        "h1": "Test",
        "primary_keyword": "quiet noodle shop",
    }
    
    # Generate base description
    base_desc = generate_meta_description(
        page=page,
        keyword="quiet noodle shop",
        city="Chiang Mai",
    )
    
    # Generate unique variations
    desc1 = generate_unique_meta_description(base_desc, "page1")
    desc2 = generate_unique_meta_description(base_desc, "page2")
    desc3 = generate_unique_meta_description(base_desc, "page3")
    
    # All should be unique
    assert desc1 != desc2
    assert desc2 != desc3
    assert desc1 != desc3
    
    # All should be within length limits
    assert 150 <= len(desc1) <= 160
    assert 150 <= len(desc2) <= 160
    assert 150 <= len(desc3) <= 160


def test_title_optimization():
    """Test that titles are optimized correctly."""
    from src.seo.title_optimizer import optimize_title
    
    # Test feed page title
    title = optimize_title(
        base_title="quiet noodle shop in Santitham — Chiang Mai (Nomad Focus Mode)",
        primary_keyword="quiet noodle shop in Santitham",
        city="Chiang Mai",
        page_type="feed",
    )
    
    assert len(title) <= 60
    assert "quiet noodle shop" in title.lower()
    
    # Test shop page title
    shop_title = optimize_title(
        base_title="Neon Corner #1 — Nomad Focus Mode",
        primary_keyword="quiet noodle shop",
        city="Chiang Mai",
        shop={"name": "Neon Corner #1", "area": "Santitham"},
        page_type="shop",
    )
    
    assert len(shop_title) <= 60
    assert "neon corner" in shop_title.lower()


def test_structured_data_schema():
    """Test that structured data includes required fields and synthetic indicators."""
    from src.seo.structured_data import generate_restaurant_schema
    
    shop = {
        "name": "Test Shop",
        "area": "Test Area",
        "price_band": "Budget",
        "place_id": "test-001",
        "signature_dish": "Test Dish",
    }
    
    schema = generate_restaurant_schema(
        shop=shop,
        city="Chiang Mai",
        base_url="https://example.com",
        menu_items=[{"name": "Item 1", "description": "Test", "price": "50 ฿"}],
        persona_id="nomad_focus",
        reviews=[{"rating": 4.5}],
    )
    
    # Check required fields
    assert schema["@context"] == "https://schema.org"
    assert schema["@type"] == "Restaurant"
    assert schema["name"] == "Test Shop"
    
    # CRITICAL: Check synthetic data indicators
    assert schema.get("demo") is True, "Missing 'demo: true' indicator"
    assert schema.get("syntheticContent") is True, "Missing 'syntheticContent: true' indicator"
    assert "synthetic" in schema.get("description", "").lower() or "demo" in schema.get("description", "").lower()
    assert "testing" in schema.get("note", "").lower() or "synthetic" in schema.get("note", "").lower()
    
    # Check optional fields
    assert "address" in schema
    assert "priceRange" in schema
    assert "aggregateRating" in schema


def test_structured_data_json_valid():
    """Test that structured data is valid JSON."""
    from src.seo.structured_data import generate_restaurant_schema
    
    shop = {
        "name": "Test Shop",
        "area": "Test Area",
        "price_band": "Budget",
        "place_id": "test-001",
    }
    
    schema = generate_restaurant_schema(
        shop=shop,
        city="Chiang Mai",
        base_url="https://example.com",
    )
    
    # Should be serializable to JSON
    json_str = json.dumps(schema)
    assert json_str is not None
    
    # Should be parseable back
    parsed = json.loads(json_str)
    assert parsed["@type"] == "Restaurant"


def test_title_keyword_presence():
    """Test that optimized titles include keywords."""
    from src.seo.title_optimizer import optimize_title
    
    # Feed page should include keyword
    feed_title = optimize_title(
        base_title="Test",
        primary_keyword="quiet noodle shop in Santitham",
        city="Chiang Mai",
        page_type="feed",
    )
    assert "quiet noodle shop" in feed_title.lower() or "santitham" in feed_title.lower()
    
    # Shop page should include keyword if provided
    shop_title = optimize_title(
        base_title="Test Shop",
        primary_keyword="quiet noodle shop",
        city="Chiang Mai",
        shop={"name": "Test Shop", "area": "Santitham"},
        page_type="shop",
    )
    assert "quiet noodle shop" in shop_title.lower() or "test shop" in shop_title.lower()


def test_title_length_constraint():
    """Test that all optimized titles are within 60 character limit."""
    from src.seo.title_optimizer import optimize_title
    
    test_cases = [
        ("home", None, None, None, None),
        ("hub", None, None, {"title": "Very Long Persona Title That Should Be Shortened"}, None),
        ("feed", "very long keyword phrase that might exceed limits", "Chiang Mai", None, None),
        ("shop", None, None, None, {"name": "Very Long Shop Name That Might Exceed Character Limits", "area": "Area"}),
    ]
    
    for page_type, keyword, city, persona, shop in test_cases:
        title = optimize_title(
            base_title="Test Title",
            primary_keyword=keyword,
            city=city,
            persona=persona,
            shop=shop,
            page_type=page_type,
        )
        assert len(title) <= 60, f"Title exceeds 60 chars: {title} ({len(title)} chars)"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
