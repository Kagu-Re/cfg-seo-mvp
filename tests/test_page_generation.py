"""
Tests for page generation pipeline.
"""
from __future__ import annotations
from pathlib import Path
import json
import pytest
from src.config.loader import load_yaml
from src.schema.models import Persona, TraitDef
from src.pipeline.keywords import build_keyword_manifest
from src.render.env import make_env
from src.seo.urls import home_url, persona_hub_url, keyword_page_url, shop_detail_url

pytestmark = pytest.mark.integration


def test_config_loading():
    """Test that configs load correctly."""
    site_cfg = load_yaml("configs/site.yaml")
    assert "site" in site_cfg
    assert "generation" in site_cfg
    assert "paths" in site_cfg
    
    traits_cfg = load_yaml("configs/traits.yaml")
    assert "traits" in traits_cfg
    
    personas_cfg = load_yaml("configs/personas.yaml")
    assert "personas" in personas_cfg


def test_template_env_creation():
    """Test that Jinja environment can be created."""
    site_cfg = load_yaml("configs/site.yaml")
    env = make_env(site_cfg["paths"]["templates_dir"])
    
    # Check that key templates exist
    assert env.get_template("pages/home.html") is not None
    assert env.get_template("pages/persona_hub.html") is not None
    assert env.get_template("feeds/noodle_feed.html") is not None
    assert env.get_template("pages/shop_detail.html") is not None


def test_keyword_manifest_generation():
    """Test keyword manifest generation."""
    personas_cfg = load_yaml("configs/personas.yaml")
    keyword_map = load_yaml("configs/keyword_map.yaml")
    
    persona = Persona(**personas_cfg["personas"][0])
    primary_kw = persona.keyword_theme.get("primary", [])
    
    manifest = build_keyword_manifest(primary_kw, keyword_map)
    assert isinstance(manifest, list)
    assert len(manifest) > 0
    assert all(isinstance(kw, str) for kw in manifest)


def test_url_generation():
    """Test URL generation functions."""
    home = home_url()
    assert home == "/"
    
    hub = persona_hub_url("test_persona")
    assert hub == "/personas/test_persona"
    
    kw_page = keyword_page_url("test_persona", "test-keyword")
    assert kw_page == "/personas/test_persona/test-keyword"
    
    shop = shop_detail_url("test_persona", "SHOP-001")
    assert shop == "/personas/test_persona/shops/shop-001"


def test_template_rendering_with_minimal_data():
    """Test that templates can render with minimal valid data."""
    site_cfg = load_yaml("configs/site.yaml")
    personas_cfg = load_yaml("configs/personas.yaml")
    claims_cfg = load_yaml("configs/claims_policy.yaml")
    
    env = make_env(site_cfg["paths"]["templates_dir"])
    persona = Persona(**personas_cfg["personas"][0])
    
    # Test home page template
    home_t = env.get_template("pages/home.html")
    html = home_t.render(
        site=site_cfg["site"],
        persona=persona.model_dump(),
        page={"title": "Test", "h1": "Test", "generated_at": "2026-01-12", "primary_keyword": ""},
        urls={"home": home_url(), "persona_hub": home_url()},
        personas=[{"title": "Test", "tagline": "Test", "href": "/test"}],
    )
    assert isinstance(html, str)
    assert len(html) > 0
    assert "Test" in html
    
    # Test persona hub template
    hub_t = env.get_template("pages/persona_hub.html")
    html = hub_t.render(
        site=site_cfg["site"],
        persona=persona.model_dump(),
        page={"title": "Test", "h1": "Test", "generated_at": "2026-01-12", "primary_keyword": ""},
        urls={"home": home_url(), "persona_hub": persona_hub_url(persona.id)},
        pages=[{"href": "/test", "text": "Test"}],
    )
    assert isinstance(html, str)
    assert len(html) > 0


def test_shop_view_rendering():
    """Test that shop view can be built and rendered."""
    from src.render.helpers import build_shop_view
    from src.synth.generate import generate_shops
    from src.config.loader import load_yaml
    
    site_cfg = load_yaml("configs/site.yaml")
    personas_cfg = load_yaml("configs/personas.yaml")
    traits_cfg = load_yaml("configs/traits.yaml")
    
    # Generate a test shop
    shops = generate_shops(city="Chiang Mai", areas=["Old City"], n=1, seed=42)
    assert len(shops) > 0
    shop = shops[0]
    
    # Load persona and traits
    persona = Persona(**personas_cfg["personas"][0])
    trait_defs = {}
    for t in traits_cfg.get("traits", []):
        td = TraitDef(**t)
        trait_defs[td.id] = td
    
    # Build shop view
    view = build_shop_view(shop, persona, trait_defs, keyword="test", use_ai=False)
    
    assert "name" in view
    assert "area" in view
    assert "price_band" in view
    assert "persona_score" in view
    assert "highlights" in view
    assert isinstance(view["highlights"], list)


def test_manifest_creation():
    """Test that manifest can be written."""
    from src.pipeline.manifest import write_manifest
    from pathlib import Path
    import tempfile
    
    with tempfile.TemporaryDirectory() as tmpdir:
        manifest_path = Path(tmpdir) / "test_manifest.json"
        pages = [
            {"type": "keyword_page", "persona": "test", "keyword": "test", "path": "/test"}
        ]
        quality = {"max_keyword_density": 0.02}
        
        write_manifest(manifest_path, pages, quality)
        
        assert manifest_path.exists()
        content = json.loads(manifest_path.read_text())
        assert "pages" in content
        assert "quality" in content
        assert len(content["pages"]) == 1


def test_sitemap_generation():
    """Test sitemap generation."""
    from src.seo.sitemap import build_sitemap
    
    paths = ["/", "/personas/test/index.html", "/personas/test/shops/shop-1.html"]
    base_url = "http://localhost"
    
    sitemap = build_sitemap(base_url, paths)
    
    assert isinstance(sitemap, str)
    assert "<?xml" in sitemap
    assert "sitemap" in sitemap.lower()
    assert "http://localhost/" in sitemap


def test_shop_detail_template_variables():
    """Test that shop detail template has all required variables."""
    from src.synth.generate import generate_shops
    from src.render.env import make_env
    from src.config.loader import load_yaml
    from src.render.helpers import build_shop_view
    from src.render.signature_description import generate_signature_dish_description
    
    site_cfg = load_yaml("configs/site.yaml")
    personas_cfg = load_yaml("configs/personas.yaml")
    traits_cfg = load_yaml("configs/traits.yaml")
    claims_cfg = load_yaml("configs/claims_policy.yaml")
    
    env = make_env(site_cfg["paths"]["templates_dir"])
    shops = generate_shops(city="Chiang Mai", areas=["Old City"], n=1, seed=42)
    shop = shops[0]
    
    persona = Persona(**personas_cfg["personas"][0])
    trait_defs = {}
    for t in traits_cfg.get("traits", []):
        td = TraitDef(**t)
        trait_defs[td.id] = td
    
    v = build_shop_view(shop, persona, trait_defs, keyword="test", use_ai=False)
    chips = []
    for tid, est in shop.traits.items():
        if est.value is None:
            continue
        td = trait_defs.get(tid)
        if td:
            chips.append({"label": td.label, "value": est.value, "confidence": est.confidence})
    chips = chips[:12]
    
    menu_items = [item.model_dump() for item in shop.menu]
    
    detail_t = env.get_template("pages/shop_detail.html")
    html = detail_t.render(
        site=site_cfg["site"],
        persona=persona.model_dump(),
        page={"title": f"{shop.name} — {persona.title}", "h1": shop.name, "generated_at": "2026-01-12", "primary_keyword": "test"},
        urls={"home": home_url(), "persona_hub": persona_hub_url(persona.id)},
        labels=claims_cfg.get("labels", {}),
        shop={
            "name": shop.name,
            "area": shop.area,
            "price_band": shop.price_band,
            "truth_notes": shop.truth_notes,
            "chips": chips,
            "menu": menu_items,
            "signature_dish": shop.signature_dish,
            "signature_dish_description": generate_signature_dish_description(persona) if shop.signature_dish else None,
            "descriptions": shop.descriptions,
            "reviews": [],
        },
        menu_item_reviews={},
        related_keywords=[],
    )
    
    assert isinstance(html, str)
    assert len(html) > 0
    assert shop.name in html
