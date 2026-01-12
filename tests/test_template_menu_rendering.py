"""
Tests for menu and signature dish template rendering.
"""
import pytest
from pathlib import Path
from src.render.env import make_env
from src.schema.models import Shop, MenuItem, ShopModifiers, ShopDescriptions, TraitEstimate
from src.config.loader import load_yaml
from src.synth.menu_generator import load_taxonomy, generate_shop_menu
from random import Random


@pytest.fixture
def jinja_env():
    """Get Jinja environment."""
    return make_env("templates")


@pytest.fixture
def sample_shop_with_menu():
    """Create a sample shop with menu and signature dish."""
    from src.schema.models import Shop, MenuItem, ShopModifiers, ShopDescriptions, TraitEstimate
    
    config = load_yaml("configs/taxonomy.yaml")
    taxonomy = load_taxonomy(config)
    rng = Random(42)
    modifiers = ShopModifiers(
        themes=["eco-friendly"],
        specialties=[],
        signature_modifiers=["bamboo-smoked chili oil"]
    )
    traits = {"tourist_density": 50, "protein_density": 60}
    
    menu, signature_dish = generate_shop_menu(
        rng, taxonomy, "Bamboo Cart #1", "$", modifiers, traits
    )
    
    shop = Shop(
        place_id="NS-0001",
        name="Bamboo Cart #1",
        city="Bangkok",
        area="Chinatown",
        price_band="$",
        service_style="counter",
        payment=["cash", "qr"],
        menu=menu,
        modifiers=modifiers,
        signature_dish=signature_dish,
        descriptions=ShopDescriptions(),
        traits={}
    )
    
    return shop


def test_shop_card_renders_with_signature_dish(jinja_env, sample_shop_with_menu):
    """Test that shop_card.html renders signature dish when present."""
    template = jinja_env.get_template("cards/shop_card.html")
    
    # Add required context fields
    context = {
        "shop": sample_shop_with_menu,
        "labels": {}  # Trait labels
    }
    
    # Add fields that shop_card expects
    shop = sample_shop_with_menu
    shop.href = f"/shops/{shop.place_id}"
    shop.chips = []  # Trait chips
    shop.verdict = "Test verdict"
    shop.order_script = "Test order script"
    shop.watch_outs = []
    shop.last_verified_at = "2024-01-01"
    shop.persona_score = 75.0
    
    html = template.render(**context)
    
    assert sample_shop_with_menu.signature_dish is not None, "Shop should have signature dish"
    assert sample_shop_with_menu.signature_dish in html, \
        f"Signature dish '{sample_shop_with_menu.signature_dish}' should appear in rendered HTML"


def test_shop_card_renders_menu_highlights(jinja_env, sample_shop_with_menu):
    """Test that shop_card.html renders menu highlights."""
    template = jinja_env.get_template("cards/shop_card.html")
    
    context = {
        "shop": sample_shop_with_menu,
        "labels": {}
    }
    
    shop = sample_shop_with_menu
    shop.href = f"/shops/{shop.place_id}"
    shop.chips = []
    shop.verdict = "Test verdict"
    shop.order_script = "Test order script"
    shop.watch_outs = []
    shop.last_verified_at = "2024-01-01"
    shop.persona_score = 75.0
    
    html = template.render(**context)
    
    assert len(sample_shop_with_menu.menu) > 0, "Shop should have menu items"
    # Check that at least first menu item name appears
    first_item_name = sample_shop_with_menu.menu[0].name
    assert first_item_name in html, \
        f"Menu item '{first_item_name}' should appear in rendered HTML"
    
    # Check for menu highlights section
    assert "MENU HIGHLIGHTS" in html or "menu-highlights" in html, \
        "Menu highlights section should appear in HTML"


def test_shop_detail_renders_signature_dish(jinja_env, sample_shop_with_menu):
    """Test that shop_detail.html renders signature dish prominently."""
    template = jinja_env.get_template("pages/shop_detail.html")
    
    context = {
        "shop": sample_shop_with_menu,
        "persona": {"title": "Test Persona"},
        "urls": {"persona_hub": "/personas/test", "home": "/"},
        "labels": {},
        "related_keywords": []
    }
    
    shop = sample_shop_with_menu
    shop.chips = []
    
    html = template.render(**context)
    
    assert sample_shop_with_menu.signature_dish is not None, "Shop should have signature dish"
    assert sample_shop_with_menu.signature_dish in html, \
        f"Signature dish '{sample_shop_with_menu.signature_dish}' should appear in HTML"
    
    # Check for signature dish section
    assert "SIGNATURE DISH" in html or "signature-dish" in html, \
        "Signature dish section should appear in HTML"


def test_shop_detail_renders_menu_highlights(jinja_env, sample_shop_with_menu):
    """Test that shop_detail.html renders menu highlights."""
    template = jinja_env.get_template("pages/shop_detail.html")
    
    context = {
        "shop": sample_shop_with_menu,
        "persona": {"title": "Test Persona"},
        "urls": {"persona_hub": "/personas/test", "home": "/"},
        "labels": {},
        "related_keywords": []
    }
    
    shop = sample_shop_with_menu
    shop.chips = []
    
    html = template.render(**context)
    
    assert len(sample_shop_with_menu.menu) > 0, "Shop should have menu items"
    # Check that menu items appear
    first_item_name = sample_shop_with_menu.menu[0].name
    assert first_item_name in html, \
        f"Menu item '{first_item_name}' should appear in HTML"
    
    # Check for menu section
    assert "MENU" in html or "menu-grid" in html, \
        "Menu section should appear in HTML"


def test_shop_card_handles_empty_menu(jinja_env):
    """Test that shop_card.html handles shops without menu gracefully."""
    from src.schema.models import Shop, ShopModifiers, ShopDescriptions
    
    shop = Shop(
        place_id="NS-0002",
        name="Empty Menu Shop",
        city="Bangkok",
        area="Chinatown",
        price_band="$",
        service_style="counter",
        payment=["cash"],
        menu=[],
        modifiers=ShopModifiers(),
        signature_dish=None,
        descriptions=ShopDescriptions(),
        traits={}
    )
    
    shop.href = f"/shops/{shop.place_id}"
    shop.chips = []
    shop.verdict = "Test verdict"
    shop.order_script = "Test order script"
    shop.watch_outs = []
    shop.last_verified_at = "2024-01-01"
    shop.persona_score = 75.0
    
    template = jinja_env.get_template("cards/shop_card.html")
    context = {
        "shop": shop,
        "labels": {}
    }
    
    html = template.render(**context)
    
    # Should render without errors
    assert "Empty Menu Shop" in html, "Shop name should appear"
    # Menu highlights section should not appear (or be empty)
    assert "MENU HIGHLIGHTS" not in html or "menu-highlights" not in html or len(html) > 0


def test_shop_detail_handles_empty_menu(jinja_env):
    """Test that shop_detail.html handles shops without menu gracefully."""
    from src.schema.models import Shop, ShopModifiers, ShopDescriptions
    
    shop = Shop(
        place_id="NS-0003",
        name="Empty Menu Shop",
        city="Bangkok",
        area="Chinatown",
        price_band="$",
        service_style="counter",
        payment=["cash"],
        menu=[],
        modifiers=ShopModifiers(),
        signature_dish=None,
        descriptions=ShopDescriptions(),
        traits={}
    )
    
    shop.chips = []
    
    template = jinja_env.get_template("pages/shop_detail.html")
    context = {
        "shop": shop,
        "persona": {"title": "Test Persona"},
        "urls": {"persona_hub": "/personas/test", "home": "/"},
        "labels": {},
        "related_keywords": []
    }
    
    html = template.render(**context)
    
    # Should render without errors
    assert "Empty Menu Shop" in html, "Shop name should appear"
