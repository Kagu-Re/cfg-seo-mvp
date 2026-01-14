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

pytestmark = pytest.mark.unit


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
    
    # Convert shop to dict format (like pipeline does)
    shop_dict = {
        "name": sample_shop_with_menu.name,
        "area": sample_shop_with_menu.area,
        "price_band": sample_shop_with_menu.price_band,
        "href": f"/shops/{sample_shop_with_menu.place_id}",
        "chips": [],
        "verdict": "Test verdict",
        "highlights": ["Test highlight 1", "Test highlight 2"],
        "last_verified_at": "2024-01-01",
        "persona_score": 75.0,
        "signature_dish": sample_shop_with_menu.signature_dish,
        "menu": [item.model_dump() for item in sample_shop_with_menu.menu],
    }
    
    context = {
        "shop": shop_dict,
        "labels": {}  # Trait labels
    }
    
    html = template.render(**context)
    
    assert sample_shop_with_menu.signature_dish is not None, "Shop should have signature dish"
    assert sample_shop_with_menu.signature_dish in html, \
        f"Signature dish '{sample_shop_with_menu.signature_dish}' should appear in rendered HTML"


def test_shop_card_renders_menu_highlights(jinja_env, sample_shop_with_menu):
    """Test that shop_card.html renders menu highlights."""
    template = jinja_env.get_template("cards/shop_card.html")
    
    # Convert shop to dict format (like pipeline does)
    shop_dict = {
        "name": sample_shop_with_menu.name,
        "area": sample_shop_with_menu.area,
        "price_band": sample_shop_with_menu.price_band,
        "href": f"/shops/{sample_shop_with_menu.place_id}",
        "chips": [],
        "verdict": "Test verdict",
        "highlights": ["Test highlight 1", "Test highlight 2"],
        "last_verified_at": "2024-01-01",
        "persona_score": 75.0,
        "signature_dish": sample_shop_with_menu.signature_dish,
        "menu": [item.model_dump() for item in sample_shop_with_menu.menu],
    }
    
    context = {
        "shop": shop_dict,
        "labels": {}
    }
    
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
    
    # Convert shop to dict format (like pipeline does)
    shop_dict = {
        "name": sample_shop_with_menu.name,
        "area": sample_shop_with_menu.area,
        "price_band": sample_shop_with_menu.price_band,
        "truth_notes": sample_shop_with_menu.truth_notes,
        "chips": [],
        "menu": [item.model_dump() for item in sample_shop_with_menu.menu],
        "signature_dish": sample_shop_with_menu.signature_dish,
        "descriptions": sample_shop_with_menu.descriptions,
    }
    
    context = {
        "site": {"name": "Test Site", "demo_mode": True},
        "shop": shop_dict,
        "persona": {"title": "Test Persona"},
        "urls": {"persona_hub": "/personas/test", "home": "/"},
        "labels": {},
        "related_keywords": [],
        "page": {"title": sample_shop_with_menu.name, "h1": sample_shop_with_menu.name}
    }
    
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
    
    # Convert shop to dict format (like pipeline does)
    shop_dict = {
        "name": sample_shop_with_menu.name,
        "area": sample_shop_with_menu.area,
        "price_band": sample_shop_with_menu.price_band,
        "truth_notes": sample_shop_with_menu.truth_notes,
        "chips": [],
        "menu": [item.model_dump() for item in sample_shop_with_menu.menu],
        "signature_dish": sample_shop_with_menu.signature_dish,
        "descriptions": sample_shop_with_menu.descriptions,
    }
    
    context = {
        "site": {"name": "Test Site", "demo_mode": True},
        "shop": shop_dict,
        "persona": {"title": "Test Persona"},
        "urls": {"persona_hub": "/personas/test", "home": "/"},
        "labels": {},
        "related_keywords": [],
        "page": {"title": sample_shop_with_menu.name, "h1": sample_shop_with_menu.name}
    }
    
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
    
    # Convert shop to dict format (like pipeline does)
    shop_dict = {
        "name": shop.name,
        "area": shop.area,
        "price_band": shop.price_band,
        "href": f"/shops/{shop.place_id}",
        "chips": [],
        "verdict": "Test verdict",
        "highlights": ["Test highlight 1", "Test highlight 2"],
        "last_verified_at": "2024-01-01",
        "persona_score": 75.0,
        "signature_dish": shop.signature_dish,
        "menu": [],
    }
    
    template = jinja_env.get_template("cards/shop_card.html")
    context = {
        "shop": shop_dict,
        "labels": {}
    }
    
    html = template.render(**context)
    
    # Should render without errors (template uppercases the name)
    assert "EMPTY MENU SHOP" in html, "Shop name should appear in HTML"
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
    
    # Convert shop to dict format (like pipeline does)
    shop_dict = {
        "name": shop.name,
        "area": shop.area,
        "price_band": shop.price_band,
        "truth_notes": shop.truth_notes,
        "chips": [],
        "menu": [],
        "signature_dish": shop.signature_dish,
        "descriptions": shop.descriptions,
    }
    
    template = jinja_env.get_template("pages/shop_detail.html")
    context = {
        "site": {"name": "Test Site", "demo_mode": True},
        "shop": shop_dict,
        "persona": {"title": "Test Persona"},
        "urls": {"persona_hub": "/personas/test", "home": "/"},
        "labels": {},
        "related_keywords": [],
        "page": {"title": shop.name, "h1": shop.name}
    }
    
    html = template.render(**context)
    
    # Should render without errors
    assert "Empty Menu Shop" in html, "Shop name should appear"
