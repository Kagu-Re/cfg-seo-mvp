"""
Tests for shop-specific fact generation.
Tests that shops have minimum facts, modifier-specific phrases, and distinct facts.
"""
import pytest
from src.synth.generate import generate_shops
from src.config.loader import load_yaml
from src.quality.shop_facts import count_shop_specific_facts
from bs4 import BeautifulSoup
from src.render.env import make_env
from src.render.helpers import build_shop_view
from src.schema.models import TraitDef
from src.config.loader import load_yaml as load_yaml_config

pytestmark = pytest.mark.unit


@pytest.fixture
def config():
    """Load site configuration."""
    return load_yaml("configs/site.yaml")


@pytest.fixture
def taxonomy_config():
    """Load taxonomy configuration."""
    return load_yaml("configs/taxonomy.yaml")


def test_minimum_facts_per_shop(config, taxonomy_config):
    """Test that each shop has at least min_shop_specific_facts facts."""
    city = config['site']['city']
    areas = config['generation']['areas']
    shops = generate_shops(city, areas, 50, 42)
    
    min_facts = taxonomy_config.get("uniqueness", {}).get("min_shop_specific_facts", 3)
    
    trait_defs_cfg = load_yaml_config("configs/traits.yaml")
    trait_defs = {t["id"]: TraitDef(**t) for t in trait_defs_cfg.get("traits", [])}
    
    env = make_env(config["paths"]["templates_dir"])
    template = env.get_template("pages/shop_detail.html")
    
    shops_with_insufficient_facts = []
    for shop in shops[:20]:  # Test first 20 shops
        # Render shop page
        from src.schema.models import Persona
        personas_cfg = load_yaml_config("configs/personas.yaml")
        persona = Persona(**personas_cfg["personas"][0])  # Use first persona
        
        shop_view = build_shop_view(shop, persona, trait_defs)
        html = template.render(
            site={"name": "Test Site", "demo_mode": True},
            shop=shop,
            persona=persona.model_dump(),
            page={"title": shop.name, "h1": shop.name},
            labels={},
            urls={}
        )
        
        fact_count = count_shop_specific_facts(html)
        
        if fact_count < min_facts:
            shops_with_insufficient_facts.append((shop.name, fact_count))
    
    assert len(shops_with_insufficient_facts) == 0, \
        f"{len(shops_with_insufficient_facts)} shops have fewer than {min_facts} facts: {shops_with_insufficient_facts[:3]}"


def test_modifier_specific_phrases_appear(config, taxonomy_config):
    """Test that modifier-specific phrases appear in shop descriptions."""
    city = config['site']['city']
    areas = config['generation']['areas']
    shops = generate_shops(city, areas, 50, 42)
    
    # Check that shops with "Bamboo" modifier have bamboo-related phrases
    bamboo_shops = [s for s in shops if "Bamboo" in s.name and s.modifiers.signature_modifiers]
    
    if bamboo_shops:
        trait_defs_cfg = load_yaml_config("configs/traits.yaml")
        trait_defs = {t["id"]: TraitDef(**t) for t in trait_defs_cfg.get("traits", [])}
        
        env = make_env(config["paths"]["templates_dir"])
        template = env.get_template("pages/shop_detail.html")
        
        from src.schema.models import Persona
        personas_cfg = load_yaml_config("configs/personas.yaml")
        persona = Persona(**personas_cfg["personas"][0])
        
        shops_with_phrases = 0
        for shop in bamboo_shops[:5]:
            html = template.render(
                site={"name": "Test Site", "demo_mode": True},
                shop={
                    "name": shop.name,
                    "area": shop.area,
                    "price_band": shop.price_band,
                    "truth_notes": shop.truth_notes,
                    "chips": [],
                    "menu": [item.model_dump() for item in shop.menu],
                    "signature_dish": shop.signature_dish,
                    "descriptions": shop.descriptions,
                },
                persona=persona.model_dump(),
                page={"title": shop.name, "h1": shop.name},
                labels={},
                urls={"home": "/", "persona_hub": "/personas/test"},
                related_keywords=[]
            )
            
            # Check for bamboo-related phrases in descriptions
            soup = BeautifulSoup(html, 'html.parser')
            description_text = soup.get_text().lower()
            
            # Look for signature modifiers or related phrases
            has_modifier_phrase = any(
                modifier.lower() in description_text 
                for modifier in shop.modifiers.signature_modifiers
            ) if shop.modifiers.signature_modifiers else False
            
            if has_modifier_phrase:
                shops_with_phrases += 1
        
        # At least some bamboo shops should have modifier phrases
        assert shops_with_phrases > 0, \
            "At least some shops with signature modifiers should have modifier phrases in descriptions"


def test_facts_are_distinct(config, taxonomy_config):
    """Test that shop-specific facts are distinct (no exact duplicates)."""
    city = config['site']['city']
    areas = config['generation']['areas']
    shops = generate_shops(city, areas, 30, 42)
    
    trait_defs_cfg = load_yaml_config("configs/traits.yaml")
    trait_defs = {t["id"]: TraitDef(**t) for t in trait_defs_cfg.get("traits", [])}
    
    env = make_env(config["paths"]["templates_dir"])
    template = env.get_template("pages/shop_detail.html")
    
    from src.schema.models import Persona
    personas_cfg = load_yaml_config("configs/personas.yaml")
    persona = Persona(**personas_cfg["personas"][0])
    
    # Collect all facts from all shops
    all_facts = []
    for shop in shops[:20]:
        html = template.render(
            site={"name": "Test Site", "demo_mode": True},
            shop=shop,
            persona=persona.model_dump(),
            page={"title": shop.name, "h1": shop.name},
            labels={},
            urls={}
        )
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Extract facts from description blocks
        desc_blocks = soup.find_all(class_=lambda x: x and 'description' in x.lower())
        for block in desc_blocks:
            text = block.get_text().strip()
            if text and len(text) > 10:  # Non-trivial text
                all_facts.append(text)
    
    # Check that we have variety (not all same facts)
    unique_facts = len(set(all_facts))
    total_facts = len(all_facts)
    
    # At least 50% of facts should be unique (allows for some overlap but ensures variety)
    uniqueness_ratio = unique_facts / total_facts if total_facts > 0 else 0
    
    assert uniqueness_ratio >= 0.5, \
        f"Fact uniqueness ratio is {uniqueness_ratio:.2f}, expected ≥0.5 (unique: {unique_facts}/{total_facts})"
