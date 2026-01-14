"""
Integration tests for keyword integration (G3.1, G3.2) with SEO foundation.

Tests that SEO chips and keyword weaving work together with meta descriptions,
structured data, and titles.
"""
import pytest
from pathlib import Path

pytestmark = [pytest.mark.seo, pytest.mark.integration]


def test_seo_chips_loading():
    """Test that SEO chips config loads correctly."""
    from src.config.description_loaders import load_seo_chips, validate_seo_chips
    
    chips = load_seo_chips()
    assert chips is not None, "SEO chips should load"
    assert "version" in chips, "Should have version field"
    assert "keywords" in chips, "Should have keywords section"
    assert len(chips["keywords"]) > 0, "Should have keyword entries"
    
    # Validate structure
    assert validate_seo_chips(chips), "SEO chips should be valid"


def test_chip_selection_with_persona():
    """Test that chip selection uses persona weighting."""
    from src.seo.chip_selector import select_seo_chips
    from src.config.description_loaders import load_seo_chips
    from random import Random
    
    chips = load_seo_chips()
    assert chips is not None
    
    rng = Random(42)
    
    # Test with persona that prefers the keyword
    nomad_persona = {"id": "nomad_focus"}
    selected = select_seo_chips(
        primary_keyword="quiet noodle shop",
        seo_chips=chips,
        persona=nomad_persona,
        rng=rng,
    )
    
    assert len(selected) > 0, "Should select chips"
    assert all(isinstance(chip, str) for chip in selected), "All chips should be strings"
    
    # Test without persona (should still work)
    selected_no_persona = select_seo_chips(
        primary_keyword="quiet noodle shop",
        seo_chips=chips,
        persona=None,
        rng=rng,
    )
    assert len(selected_no_persona) > 0, "Should work without persona"


def test_keyword_weaving_density():
    """Test that keyword weaving respects 2% density limit."""
    from src.seo.keyword_weaver import weave_keywords, validate_keyword_density
    from src.config.description_loaders import load_seo_chips
    from random import Random
    
    chips = load_seo_chips()
    rng = Random(42)
    
    description = "A cozy noodle shop with traditional decor and friendly service. The atmosphere is warm and inviting."
    keyword = "quiet noodle shop"
    
    result = weave_keywords(
        description=description,
        primary_keyword=keyword,
        seo_chips=chips,
        persona={"id": "nomad_focus"},
        rng=rng,
    )
    
    # Should respect density limit
    assert validate_keyword_density(result, keyword, max_density=0.02), "Density should be under 2%"
    
    # Result should be different from original (if weaving occurred)
    # or same if density already high
    assert isinstance(result, str), "Should return string"


def test_keyword_weaving_fallback():
    """Test that keyword weaving works without SEO chips."""
    from src.seo.keyword_weaver import weave_keywords
    from random import Random
    
    rng = Random(42)
    description = "A cozy noodle shop with traditional decor."
    keyword = "quiet noodle shop"
    
    # Should work without SEO chips (uses simple variations)
    result = weave_keywords(
        description=description,
        primary_keyword=keyword,
        seo_chips=None,
        persona=None,
        rng=rng,
    )
    
    assert isinstance(result, str), "Should return string"
    assert len(result) >= len(description), "Should not shorten description"


def test_full_seo_pipeline_integration():
    """Test that all SEO features work together."""
    from src.seo.meta_generator import generate_meta_description
    from src.seo.structured_data import generate_restaurant_schema
    from src.seo.title_optimizer import optimize_title
    from src.seo.keyword_weaver import weave_keywords, validate_keyword_density
    from src.config.description_loaders import load_seo_chips
    from random import Random
    
    # Load SEO chips
    chips = load_seo_chips()
    
    # Test data
    shop = {
        "name": "Test Shop",
        "area": "Test Area",
        "price_band": "Budget",
        "place_id": "test-001",
    }
    keyword = "quiet noodle shop"
    city = "Chiang Mai"
    persona = {"id": "nomad_focus", "title": "Nomad Focus"}
    rng = Random(42)
    
    # Generate meta description
    page = {"title": "Test", "h1": "Test", "primary_keyword": keyword}
    meta_desc = generate_meta_description(
        page=page,
        keyword=keyword,
        city=city,
        persona=persona,
    )
    assert meta_desc is not None
    assert 145 <= len(meta_desc) <= 160
    
    # Generate structured data
    schema = generate_restaurant_schema(
        shop=shop,
        city=city,
        base_url="https://example.com",
        persona_id=persona["id"],
    )
    assert schema["@type"] == "Restaurant"
    assert schema.get("demo") is True
    
    # Optimize title
    title = optimize_title(
        base_title="Test Title",
        primary_keyword=keyword,
        city=city,
        persona=persona,
        page_type="feed",
    )
    assert len(title) <= 60
    assert keyword.lower() in title.lower() or "quiet" in title.lower()
    
    # Weave keywords
    description = "A cozy noodle shop with traditional decor."
    if chips:
        weaved = weave_keywords(
            description=description,
            primary_keyword=keyword,
            seo_chips=chips,
            persona=persona,
            rng=rng,
        )
        assert validate_keyword_density(weaved, keyword), "Density should be valid"
    
    # All features should work together
    assert True, "Full SEO pipeline integration successful"


def test_keyword_weaving_feature_flag():
    """Test that keyword weaving respects feature flag."""
    # This tests the config loading, not the actual flag check in pipeline
    from src.config.loader import load_yaml
    
    site_cfg = load_yaml("configs/site.yaml")
    use_keyword_weaving = site_cfg.get("seo", {}).get("use_keyword_weaving", True)
    
    assert isinstance(use_keyword_weaving, bool), "Feature flag should be boolean"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
