# Migration Guide

**Purpose**: Document recommended migration patterns for the CFG SEO MVP codebase.

This guide covers migration strategies for schema changes, config updates, code refactoring, and data source transitions while maintaining backward compatibility and system stability.

---

## Table of Contents

1. [Migration Principles](#migration-principles)
2. [Schema/Model Migrations](#schemamodel-migrations)
3. [Config Migrations](#config-migrations)
4. [Code Refactoring Migrations](#code-refactoring-migrations)
5. [Data Source Migrations](#data-source-migrations)
6. [Backward Compatibility Patterns](#backward-compatibility-patterns)
7. [Testing Migration Patterns](#testing-migration-patterns)
8. [Incremental Migration Strategy](#incremental-migration-strategy)
9. [Migration Checklist](#migration-checklist)
10. [Real-World Examples](#real-world-examples)
11. [Anti-Patterns to Avoid](#anti-patterns-to-avoid)

---

## Migration Principles

Before starting any migration, follow these core principles:

1. **Additive First**: Add new fields/types before removing old ones
2. **Feature Flags**: Use flags to control gradual rollout
3. **Backward Compatible**: Old code should continue working during migration
4. **Gradual Rollout**: Migrate incrementally, not all at once
5. **Test Thoroughly**: Test both old and new code paths
6. **Monitor Closely**: Watch for regressions and performance issues
7. **Document Changes**: Update documentation with migration guides
8. **Rollback Plan**: Always have a way to revert if migration fails

---

## Schema/Model Migrations

### Pattern 1: Additive Changes First

**When to use**: Adding new fields to Pydantic models

```python
# ✅ GOOD: Add new field as Optional first
class MenuItem(BaseModel):
    # Existing fields...
    id: str
    name: str
    description: str
    
    # NEW: Add as optional with default
    origin_id: str = ""  # New field with default
    variation_kind: Optional[str] = None  # New optional field

# ❌ BAD: Remove field immediately (breaks existing code)
class MenuItem(BaseModel):
    # cost_thb removed - breaks existing code!
    pass
```

**Steps**:
1. Add new field with default value or `Optional`
2. Update all creation sites to use new field
3. After all code updated, make field required (if needed)
4. Remove old field in next major version

---

### Pattern 2: Deprecation → Removal

**When to use**: Removing fields or changing field types

```python
# Step 1: Mark as deprecated but keep
from pydantic import Field

class MenuItem(BaseModel):
    cost_thb: Optional[float] = Field(
        default=None, 
        deprecated=True,
        description="Deprecated: Use price_range instead"
    )
    
# Step 2: Add migration helper
def migrate_menu_item(old_data: Dict) -> Dict:
    """Convert old MenuItem format to new format."""
    if "cost_thb" in old_data:
        # Convert to price_range if needed
        cost = old_data.pop("cost_thb")
        if cost and "price_range" not in old_data:
            if cost < 50:
                old_data["price_range"] = "$"
            elif cost < 100:
                old_data["price_range"] = "$$"
            else:
                old_data["price_range"] = "$$$"
    return old_data

# Step 3: Remove in next major version
# (After all code migrated and tested)
```

---

### Pattern 3: Field Exclusion Migration

**When to use**: Hiding sensitive data from serialization (e.g., `truth_traits`)

```python
# Example: truth_traits exclusion (from PATCH_TODO.md Section A)
# Step 1: Add exclude=True
class Shop(BaseModel):
    truth_traits: Dict[str, int] = Field(
        default_factory=dict,
        exclude=True  # Never serialize
    )
    
# Step 2: Verify serialization
def test_truth_traits_excluded():
    """Ensure truth_traits never appears in serialized output."""
    shop = Shop(
        place_id="NS-0001",
        name="Test Shop",
        truth_traits={"speed_service": 80}  # Internal only
    )
    dumped = shop.model_dump()
    assert "truth_traits" not in dumped
    assert "place_id" in dumped  # Other fields still present

# Step 3: Update all access points
class Shop(BaseModel):
    # ... fields ...
    
    def _get_truth_trait(self, trait_id: str) -> Optional[int]:
        """Internal method to access truth traits."""
        return self.truth_traits.get(trait_id)
    
    def get_trait_estimate(self, trait_id: str) -> TraitEstimate:
        """Public method returns fuzzy estimate."""
        return self.traits.get(trait_id)
```

---

### Pattern 4: Type Migration (Dict → Model)

**When to use**: Converting unstructured data to typed models

```python
# Step 1: Create new model
class DescriptionBlock(BaseModel):
    category: str
    text: str
    confidence: Optional[float] = None

class ShopDescriptions(BaseModel):
    front: List[DescriptionBlock] = Field(default_factory=list)
    interior: List[DescriptionBlock] = Field(default_factory=list)
    kitchen: List[DescriptionBlock] = Field(default_factory=list)
    ingredients: List[DescriptionBlock] = Field(default_factory=list)

# Step 2: Add both types temporarily (if needed)
from typing import Union

class Shop(BaseModel):
    # Accept both during migration
    descriptions: Union[Dict, ShopDescriptions] = Field(default_factory=ShopDescriptions)
    
# Step 3: Add converter
def normalize_descriptions(desc: Union[Dict, str, ShopDescriptions]) -> ShopDescriptions:
    """Convert any description format to ShopDescriptions."""
    if isinstance(desc, ShopDescriptions):
        return desc
    elif isinstance(desc, dict):
        # Convert dict format
        return ShopDescriptions(**desc)
    elif isinstance(desc, str):
        # Convert old string format
        return ShopDescriptions(
            front=[DescriptionBlock(category="general", text=desc)]
        )
    else:
        return ShopDescriptions()

# Step 4: Use converter in model
class Shop(BaseModel):
    descriptions: ShopDescriptions = Field(default_factory=ShopDescriptions)
    
    @model_validator(mode='before')
    @classmethod
    def normalize_descriptions_field(cls, data: Any):
        """Normalize descriptions field during validation."""
        if isinstance(data, dict) and "descriptions" in data:
            data["descriptions"] = normalize_descriptions(data["descriptions"])
        return data

# Step 5: Remove Union, keep only new type
class Shop(BaseModel):
    descriptions: ShopDescriptions  # Only new type
```

---

## Config Migrations

### Pattern 1: Versioned Configs

**When to use**: Making breaking changes to config file structure

```yaml
# configs/phrase_templates.yaml
version: "1.0"
metadata:
  schema_version: 1
  last_updated: "2026-01-12"
  migration_notes: "Added persona_tones section"

spice_levels:
  high:
    adjectives: ["fiery", "intense", "blazing"]
    # ... rest of config
```

```python
# src/config/loader.py
def load_phrase_templates() -> Dict:
    """Load phrase templates with version migration."""
    config = load_yaml("configs/phrase_templates.yaml")
    version = config.get("version", "0.0")
    
    if version == "0.0":
        # Migrate old format
        return migrate_v0_to_v1(config)
    elif version == "1.0":
        return config
    else:
        raise ValueError(f"Unsupported version: {version}")

def migrate_v0_to_v1(old_config: Dict) -> Dict:
    """Migrate v0 config to v1 format."""
    new_config = {
        "version": "1.0",
        "metadata": {
            "schema_version": 1,
            "last_updated": "2026-01-12"
        }
    }
    # Copy existing sections
    new_config.update(old_config)
    # Add new required sections with defaults
    if "persona_tones" not in new_config:
        new_config["persona_tones"] = {}
    return new_config
```

---

### Pattern 2: Optional Config Sections

**When to use**: Adding new optional config sections

```python
# ✅ GOOD: Graceful degradation
def load_configs():
    """Load configs with fallback to defaults."""
    try:
        phrase_templates = load_phrase_templates()
        sentence_patterns = load_sentence_patterns()
        
        # Validate configs
        if phrase_templates and not validate_phrase_templates(phrase_templates):
            print("Warning: phrase_templates.yaml validation failed")
            phrase_templates = None
        if sentence_patterns and not validate_sentence_patterns(sentence_patterns):
            print("Warning: sentence_patterns.yaml validation failed")
            sentence_patterns = None
            
    except FileNotFoundError:
        print("Warning: Description configs not found, using fallback")
        phrase_templates = None
        sentence_patterns = None
    except Exception as e:
        print(f"Warning: Could not load description configs: {e}")
        print("Falling back to hardcoded generation")
        phrase_templates = None
        sentence_patterns = None
    
    return phrase_templates, sentence_patterns

# Usage: Always check for None
def generate_description(phrase_templates, sentence_patterns):
    if phrase_templates and sentence_patterns:
        # Use config-based generation
        return generate_from_configs(phrase_templates, sentence_patterns)
    else:
        # Fallback to hardcoded
        return generate_hardcoded()
```

---

### Pattern 3: Config Validation Before Migration

**When to use**: Ensuring config integrity before using new format

```python
# Step 1: Validate new config structure
def validate_phrase_templates(config: Dict) -> bool:
    """Validate phrase_templates config structure."""
    required_sections = ["spice_levels", "oiliness_levels"]
    for section in required_sections:
        if section not in config:
            print(f"Missing required section: {section}")
            return False
        
        # Validate section structure
        if not isinstance(config[section], dict):
            print(f"Invalid structure for {section}")
            return False
            
        # Validate levels exist
        required_levels = ["high", "medium_high", "medium", "low_medium", "low"]
        for level in required_levels:
            if level not in config[section]:
                print(f"Missing level {level} in {section}")
                return False
    
    return True

# Step 2: Only use if valid
def load_and_validate_phrase_templates() -> Optional[Dict]:
    """Load and validate phrase templates."""
    try:
        config = load_phrase_templates()
        if validate_phrase_templates(config):
            return config
        else:
            print("Config validation failed, using fallback")
            return None
    except Exception as e:
        print(f"Error loading config: {e}")
        return None
```

---

## Code Refactoring Migrations

### Pattern 1: Extract → Replace → Remove

**When to use**: Breaking up large files (e.g., `menu_generator.py` 1037 lines)

```python
# Step 1: Extract function to new module
# src/synth/menu_archetype.py (NEW FILE)
def select_archetype(
    rng: Random,
    shop_traits: Dict[str, int],
    shop_modifiers: ShopModifiers,
    taxonomy: Taxonomy
) -> Optional[str]:
    """Select menu archetype based on shop characteristics."""
    # Moved from menu_generator.py
    if not taxonomy.menu_archetypes:
        return None
    
    # Selection logic...
    return archetype_id

# Step 2: Update imports in original file
# src/synth/menu_generator.py
from src.synth.menu_archetype import select_archetype  # NEW import

# Keep old function commented for reference during migration
# def _select_archetype_old(...):  # OLD - remove after verification
#     pass

# Step 3: Test new module works
# tests/test_menu_archetype.py
def test_select_archetype():
    rng = Random(42)
    traits = {"tourist_density": 80}
    modifiers = ShopModifiers()
    taxonomy = load_test_taxonomy()
    
    result = select_archetype(rng, traits, modifiers, taxonomy)
    assert result is not None

# Step 4: Verify all tests pass
# Step 5: Remove old code after verification
```

---

### Pattern 2: Feature Flag Migration

**When to use**: Testing new implementation alongside old

```python
# Step 1: Add feature flag
import os

FEATURE_NEW_MENU_GENERATION = os.getenv("USE_NEW_MENU", "false").lower() == "true"

# Step 2: Implement both paths
def generate_shop_menu(
    rng: Random,
    taxonomy: Taxonomy,
    shop_name: str,
    price_band: str,
    modifiers: ShopModifiers,
    truth: Dict[str, int],
    nutrition_config: Optional[Dict] = None,
    phrase_templates: Optional[Dict] = None,
    sentence_patterns: Optional[Dict] = None
) -> Tuple[List[MenuItem], Optional[str]]:
    """Generate shop menu with feature flag."""
    if FEATURE_NEW_MENU_GENERATION:
        return _generate_menu_v2(
            rng, taxonomy, shop_name, price_band, modifiers,
            truth, nutrition_config, phrase_templates, sentence_patterns
        )
    else:
        return _generate_menu_v1(
            rng, taxonomy, shop_name, price_band, modifiers,
            truth, nutrition_config
        )

# Step 3: Test new path thoroughly
# tests/test_menu_generation_v2.py
def test_new_menu_generation():
    os.environ["USE_NEW_MENU"] = "true"
    # Test new implementation
    pass

# Step 4: Switch default after testing
FEATURE_NEW_MENU_GENERATION = True  # Enable by default

# Step 5: Remove old path after full migration
def generate_shop_menu(...):
    # Only new implementation
    return _generate_menu_v2(...)
```

---

### Pattern 3: Gradual Module Split

**When to use**: Splitting large files into smaller modules

```python
# Before: menu_generator.py (1037 lines)
# After: Split into:
#   - menu_archetype.py (archetype selection)
#   - menu_variations.py (variation logic)
#   - menu_descriptions.py (description generation)
#   - menu_nutrition.py (nutrition calculations)
#   - menu_generator.py (orchestration, ~200 lines)

# Migration steps:

# 1. Create new modules with extracted functions
# src/synth/menu_archetype.py
def select_archetype(...): pass
def load_archetype(...): pass

# src/synth/menu_variations.py
def apply_variation(...): pass
def generate_unique_item(...): pass

# src/synth/menu_descriptions.py
def generate_menu_item_description(...): pass

# 2. Add imports to menu_generator.py
from src.synth.menu_archetype import select_archetype, load_archetype
from src.synth.menu_variations import apply_variation, generate_unique_item
from src.synth.menu_descriptions import generate_menu_item_description

# 3. Update tests to import from new modules
# tests/test_menu_archetype.py
from src.synth.menu_archetype import select_archetype

# 4. Verify all tests pass
# 5. Remove old code from menu_generator.py
```

---

## Data Source Migrations

### Pattern 1: Adapter Interface (Stage 7: Synthetic → Real)

**When to use**: Migrating from synthetic data to real data sources

```python
# src/data/adapters/base.py
from abc import ABC, abstractmethod
from typing import List
from src.schema.models import Shop, User, Review

class DataAdapter(ABC):
    """Base interface for data adapters."""
    
    @abstractmethod
    def get_shops(self) -> List[Shop]:
        """Load shops from data source."""
        pass
    
    @abstractmethod
    def get_users(self) -> List[User]:
        """Load users from data source."""
        pass
    
    @abstractmethod
    def get_reviews(self, shop_id: str) -> List[Review]:
        """Load reviews for a shop."""
        pass

# src/data/adapters/synthetic.py
class SyntheticAdapter(DataAdapter):
    """Adapter for synthetic data generation."""
    
    def __init__(self, city: str, areas: List[str], seed: int):
        self.city = city
        self.areas = areas
        self.seed = seed
    
    def get_shops(self) -> List[Shop]:
        return generate_shops(self.city, self.areas, n=220, seed=self.seed)
    
    def get_users(self) -> List[User]:
        return generate_users(n=150, seed=self.seed + 1000, shops=[], menu_items=[])
    
    def get_reviews(self, shop_id: str) -> List[Review]:
        # Generate reviews for shop
        pass

# src/data/adapters/real.py (NEW - for Stage 7)
class RealDataAdapter(DataAdapter):
    """Adapter for real data sources (API, database, etc.)."""
    
    def __init__(self, api_client):
        self.client = api_client
    
    def get_shops(self) -> List[Shop]:
        """Load shops from real API/database."""
        raw_shops = self.client.fetch_shops()
        return [self._convert_to_shop(r) for r in raw_shops]
    
    def _convert_to_shop(self, raw: Dict) -> Shop:
        """Convert raw API data to Shop model."""
        return Shop(
            place_id=raw["place_id"],
            name=raw["name"],
            city=raw.get("city", "Chiang Mai"),
            area=raw.get("area", ""),
            # Map all fields...
        )

# src/pipeline/generate_pages.py
def main(
    config: str = "configs/site.yaml",
    out: str = "output",
    adapter_type: str = "synthetic"  # NEW parameter
):
    site_cfg = load_yaml(config)
    
    # Select adapter based on type
    if adapter_type == "synthetic":
        adapter = SyntheticAdapter(
            city=site_cfg["site"]["city"],
            areas=site_cfg["generation"]["areas"],
            seed=site_cfg["site"]["seed"]
        )
    elif adapter_type == "real":
        api_client = create_api_client(site_cfg.get("api", {}))
        adapter = RealDataAdapter(api_client)
    else:
        raise ValueError(f"Unknown adapter type: {adapter_type}")
    
    # Use adapter interface (same for both!)
    shops = adapter.get_shops()
    users = adapter.get_users()
    
    # Rest of pipeline unchanged...
```

---

### Pattern 2: Data Normalization Layer

**When to use**: Converting different data formats to unified model

```python
# src/data/normalizers.py
def normalize_shop(raw_shop: Dict, source: str) -> Shop:
    """Convert any shop format to Shop model."""
    if source == "synthetic":
        # Already in correct format
        return Shop(**raw_shop)
    
    elif source == "google_places":
        # Map Google Places API format
        return Shop(
            place_id=raw_shop["place_id"],
            name=raw_shop["name"],
            city=raw_shop.get("address_components", {}).get("city", ""),
            area=extract_area_from_address(raw_shop.get("vicinity", "")),
            price_band=map_price_level(raw_shop.get("price_level", 0)),
            service_style=infer_service_style(raw_shop),
            payment=extract_payment_methods(raw_shop),
            open_hours=parse_opening_hours(raw_shop.get("opening_hours", {})),
            traits=convert_ratings_to_traits(raw_shop.get("ratings", {})),
            # ... map all fields
        )
    
    elif source == "custom_api":
        # Map custom API format
        return Shop(
            place_id=raw_shop["id"],
            name=raw_shop["display_name"],
            # ... custom mapping
        )
    
    else:
        raise ValueError(f"Unknown source: {source}")

def extract_area_from_address(vicinity: str) -> str:
    """Extract area name from Google Places vicinity."""
    # Parse "123 Street, Area Name, City"
    parts = vicinity.split(",")
    if len(parts) >= 2:
        return parts[-2].strip()
    return "Unknown"
```

---

## Backward Compatibility Patterns

### Pattern 1: Dual-Write Migration

**When to use**: Writing to both old and new format during transition

```python
def save_shop(shop: Shop, format_version: str = "both"):
    """Save shop in both old and new format during migration."""
    if format_version in ["old", "both"]:
        # Old format (for compatibility)
        old_format = {
            "id": shop.place_id,
            "name": shop.name,
            "descriptions": shop.descriptions.front[0].text if shop.descriptions.front else ""  # Old string format
        }
        write_to_old_format(old_format)
    
    if format_version in ["new", "both"]:
        # New format
        new_format = shop.model_dump()
        write_to_new_format(new_format)
```

---

### Pattern 2: Read-Old-Write-New

**When to use**: One-time migration of existing data

```python
def migrate_all_shops():
    """Migrate all shops from old format to new format."""
    old_shops = load_old_format()
    migrated = []
    
    for old_shop in old_shops:
        try:
            new_shop = convert_to_new_format(old_shop)
            save_new_format(new_shop)
            migrated.append(new_shop.place_id)
        except Exception as e:
            print(f"Failed to migrate {old_shop.get('id')}: {e}")
            # Log error but continue
    
    print(f"Migrated {len(migrated)} shops")
    return migrated

def convert_to_new_format(old_shop: Dict) -> Shop:
    """Convert old shop format to new Shop model."""
    # Handle old string descriptions
    if isinstance(old_shop.get("descriptions"), str):
        descriptions = ShopDescriptions(
            front=[DescriptionBlock(category="general", text=old_shop["descriptions"])]
        )
    else:
        descriptions = ShopDescriptions()
    
    return Shop(
        place_id=old_shop["id"],
        name=old_shop["name"],
        descriptions=descriptions,
        # ... map all fields
    )
```

---

### Pattern 3: Compatibility Shims

**When to use**: Supporting old API while migrating to new

```python
# src/compat/v1_to_v2.py
def convert_v1_to_v2(data: Dict) -> Dict:
    """Convert v1 data format to v2."""
    converted = data.copy()
    
    # Remove deprecated fields
    if "cost_thb" in converted:
        # Convert to price_range if needed
        cost = converted.pop("cost_thb")
        if cost and "price_range" not in converted:
            converted["price_range"] = infer_price_range(cost)
    
    # Convert string descriptions to structured
    if isinstance(converted.get("descriptions"), str):
        converted["descriptions"] = {
            "front": [{"category": "general", "text": converted["descriptions"]}]
        }
    
    # Convert old trait format
    if "traits" in converted and isinstance(converted["traits"], dict):
        # Check if old format (just values) or new format (TraitEstimate)
        sample_value = list(converted["traits"].values())[0] if converted["traits"] else None
        if isinstance(sample_value, int):
            # Old format: convert to TraitEstimate
            converted["traits"] = {
                k: TraitEstimate(value=v, confidence=0.5, evidence_count=1)
                for k, v in converted["traits"].items()
            }
    
    return converted

# Usage in loader
def load_shop(data: Dict) -> Shop:
    """Load shop with automatic version conversion."""
    # Detect version
    if "version" in data:
        version = data["version"]
    elif "cost_thb" in data or isinstance(data.get("descriptions"), str):
        version = "1.0"  # Old format
    else:
        version = "2.0"  # New format
    
    if version == "1.0":
        data = convert_v1_to_v2(data)
    
    return Shop(**data)
```

---

## Testing Migration Patterns

### Pattern 1: Migration Test Suite

```python
# tests/test_migrations.py
def test_shop_model_migration():
    """Test that old Shop format can be converted to new format."""
    old_data = {
        "place_id": "NS-0001",
        "name": "Test Shop",
        "descriptions": "Old string format"  # Old format
    }
    
    # Should convert successfully
    shop = Shop(**normalize_shop(old_data, "legacy"))
    assert isinstance(shop.descriptions, ShopDescriptions)
    assert len(shop.descriptions.front) > 0

def test_backward_compatibility():
    """Test that new code can read old data."""
    old_shops = load_legacy_shops()
    for old_shop in old_shops:
        shop = Shop(**convert_v1_to_v2(old_shop))
        assert shop.place_id
        assert shop.name
        # Should work with new code

def test_field_exclusion_migration():
    """Test that excluded fields don't appear in serialization."""
    shop = Shop(
        place_id="NS-0001",
        name="Test",
        truth_traits={"speed_service": 80}
    )
    dumped = shop.model_dump()
    assert "truth_traits" not in dumped
    assert "place_id" in dumped
```

---

### Pattern 2: Golden File Testing

```python
# tests/fixtures/golden_shops_v1.json (old format)
# tests/fixtures/golden_shops_v2.json (new format)

def test_migration_produces_equivalent_output():
    """Verify migration produces equivalent output."""
    v1_data = load_json("tests/fixtures/golden_shops_v1.json")
    v2_data = load_json("tests/fixtures/golden_shops_v2.json")
    
    migrated = [convert_v1_to_v2(s) for s in v1_data]
    
    # Compare essential fields (ignore deprecated)
    for old, new in zip(migrated, v2_data):
        assert old["place_id"] == new["place_id"]
        assert old["name"] == new["name"]
        # Compare descriptions (converted format)
        assert old["descriptions"]["front"][0]["text"] == new["descriptions"]["front"][0]["text"]
```

---

## Incremental Migration Strategy

### Pattern 1: Phased Rollout

```python
# Phase 1: Add new code alongside old (feature flag)
USE_NEW_DESCRIPTIONS = False  # Start disabled

def generate_descriptions(shop, persona):
    if USE_NEW_DESCRIPTIONS:
        return generate_from_configs(shop, persona)
    else:
        return generate_hardcoded(shop, persona)

# Phase 2: Enable for subset (testing)
USE_NEW_DESCRIPTIONS = shop.place_id.endswith("001")  # Only first shop

# Phase 3: Enable for all (production)
USE_NEW_DESCRIPTIONS = True

# Phase 4: Remove old code
def generate_descriptions(shop, persona):
    # Only new implementation
    return generate_from_configs(shop, persona)
```

---

### Pattern 2: Canary Deployment

```python
# Migrate 10% of shops first
def should_use_new_format(shop_id: str) -> bool:
    """Deterministic selection for canary deployment."""
    hash_value = hash(shop_id) % 100
    return hash_value < 10  # 10% canary

def process_shop(shop: Shop):
    if should_use_new_format(shop.place_id):
        # New format
        return process_v2(shop)
    else:
        # Old format
        return process_v1(shop)
```

---

## Migration Checklist

Use this checklist for every migration:

### Pre-Migration
- [ ] Create feature branch: `migration/description-of-change`
- [ ] Document current behavior (what exists now)
- [ ] Write tests for current behavior (regression tests)
- [ ] Identify all affected code paths (grep, code search)
- [ ] Estimate migration complexity and time
- [ ] Get review/approval for migration plan

### Migration Steps
- [ ] Step 1: Add new code (backward compatible)
- [ ] Step 2: Add feature flag (if needed)
- [ ] Step 3: Test new code in isolation
- [ ] Step 4: Enable for subset (canary/test)
- [ ] Step 5: Monitor and verify (logs, metrics)
- [ ] Step 6: Enable for all (full rollout)
- [ ] Step 7: Remove old code (after verification)
- [ ] Step 8: Update documentation

### Post-Migration
- [ ] All tests passing (unit, integration, e2e)
- [ ] No regressions in output (compare before/after)
- [ ] Performance acceptable (no degradation)
- [ ] Documentation updated (README, code comments)
- [ ] Code review completed
- [ ] Migration notes added to CHANGELOG.md

---

## Real-World Examples

### Example 1: Description Structure Migration

**Source**: `PATCH_TODO.md` Section D

**Pattern Used**: Type migration with converter

**Steps Taken**:
1. ✅ Created `DescriptionBlock` and `ShopDescriptions` models
2. ✅ Changed `Shop.descriptions` type from `str` to `ShopDescriptions`
3. ✅ Updated all generation code to return structured format
4. ✅ Removed template branching logic (`if isinstance(descriptions, str)`)
5. ✅ All templates now use new structure

**Result**: Type-safe descriptions, no more string fallbacks

---

### Example 2: Config-Based Descriptions

**Source**: `PATCH_TODO_v3.md`

**Pattern Used**: Optional config with fallback

**Steps Taken**:
1. ✅ Added `phrase_templates.yaml` and `sentence_patterns.yaml`
2. ✅ Made configs optional (graceful degradation)
3. ✅ Added validation before use
4. ✅ Kept old hardcoded method as fallback
5. ✅ Gradually migrated all call sites

**Result**: Config-driven generation with safe fallback

---

### Example 3: Truth Traits Exclusion

**Source**: `PATCH_TODO.md` Section A

**Pattern Used**: Security migration

**Steps Taken**:
1. ✅ Added `Field(exclude=True)` to `truth_traits`
2. ✅ Verified serialization (test added)
3. ✅ Updated all access points to use internal methods
4. ✅ Added test to prevent regression

**Result**: Sensitive data never serialized, security improved

---

## Anti-Patterns to Avoid

### ❌ Breaking Change Without Migration

```python
# BAD: Removed field without migration path
class MenuItem(BaseModel):
    # cost_thb removed - breaks existing code!
    pass
```

**Fix**: Use deprecation → removal pattern

---

### ❌ No Backward Compatibility

```python
# BAD: Fails if old config format
def load_config():
    return config["new_required_field"]  # KeyError if missing
```

**Fix**: Use optional config with defaults

---

### ❌ Big Bang Migration

```python
# BAD: Changing everything at once
def migrate_everything():
    # Changes 50 files simultaneously
    # No way to test incrementally
    pass
```

**Fix**: Use phased rollout with feature flags

---

### ❌ No Rollback Plan

```python
# BAD: Can't revert if migration fails
def migrate():
    delete_old_data()
    create_new_data()
    # What if this fails?
```

**Fix**: Keep old code until new code verified

---

### ❌ Silent Failures

```python
# BAD: Hides migration errors
def migrate():
    try:
        convert_data()
    except:
        pass  # Silent failure!
```

**Fix**: Log errors, raise exceptions, monitor

---

## Summary

**Key Takeaways**:

1. **Always be backward compatible** during migration
2. **Use feature flags** for gradual rollout
3. **Test thoroughly** before removing old code
4. **Document changes** for future reference
5. **Have a rollback plan** if migration fails
6. **Monitor closely** during migration
7. **Migrate incrementally** rather than all at once

**When in doubt**: Follow the patterns in this guide, and refer to real-world examples from the codebase (PATCH_TODO.md, PATCH_TODO_v3.md) for reference.

---

**Last Updated**: 2026-01-12  
**Version**: 1.0
