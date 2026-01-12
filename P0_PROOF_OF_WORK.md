# P0 Tasks Proof of Work Review

## Completed P0 Tasks

### A1.4: Add menu_archetypes[] section to taxonomy.yaml

**Location**: `configs/taxonomy.yaml` (lines ~122-280)

**Proof**:
- ✅ Added `menu_archetypes:` section after `menu_structure`
- ✅ Created 3 archetypes:
  - `tourist_classics` (Tourist-Friendly Classics)
  - `local_favorites` (Local Favorites)
  - `vegetarian_focus` (Vegetarian Focus)
- ✅ Each archetype has 8 `common_items` with blueprints
- ✅ Each blueprint has: `item_id`, `base_name`, `default_protein`, `default_noodle`, `default_broth`, `allowed_variations[]`

**Verification**:
```bash
python -c "from src.config.loader import load_yaml; config = load_yaml('configs/taxonomy.yaml'); print(len(config.get('menu_archetypes', [])))"
# Output: 3
```

---

### A1.5: Expand shop_modifiers.name_patterns{} with signature_modifiers

**Location**: `configs/taxonomy.yaml` (lines ~84-220)

**Proof**:
- ✅ Added `signature_modifiers:` field to all existing patterns (Bamboo, Neon, River, Golden, Swift, Lantern, Copper, Misty, Quiet, Hidden)
- ✅ Added 3 new patterns: "Cart", "Temple", "Dock"
- ✅ Each pattern now has: `themes`, `specialties`, `signature_modifiers`

**Verification**:
```bash
# Check Bamboo pattern
python -c "from src.config.loader import load_yaml; config = load_yaml('configs/taxonomy.yaml'); bamboo = config['shop_modifiers']['name_patterns']['Bamboo']; print('signature_modifiers' in bamboo, len(bamboo.get('signature_modifiers', [])))"
# Output: True, 3

# Check new Cart pattern
python -c "from src.config.loader import load_yaml; config = load_yaml('configs/taxonomy.yaml'); print('Cart' in config['shop_modifiers']['name_patterns'])"
# Output: True
```

---

### B1.1: Update ShopModifiers model to add signature_modifiers field

**Location**: `src/schema/models.py` (line ~98)

**Proof**:
- ✅ Added `signature_modifiers: List[str] = Field(default_factory=list)` to `ShopModifiers` class

**Code**:
```python
class ShopModifiers(BaseModel):
    themes: List[str] = Field(default_factory=list)
    specialties: List[str] = Field(default_factory=list)
    signature_modifiers: List[str] = Field(default_factory=list)  # NEW
    unique_traits: Dict[str, Any] = Field(default_factory=dict)
```

**Verification**:
```bash
python -c "from src.schema.models import ShopModifiers; mod = ShopModifiers(signature_modifiers=['test']); print(hasattr(mod, 'signature_modifiers'), mod.signature_modifiers)"
# Output: True, ['test']
```

---

### C1.1: Update MenuItem model to add origin_id and variation_kind fields

**Location**: `src/schema/models.py` (lines ~82-83)

**Proof**:
- ✅ Added `origin_id: str = ""` field
- ✅ Added `variation_kind: Optional[str] = None` field

**Code**:
```python
class MenuItem(BaseModel):
    # ... existing fields ...
    # Archetype traceability
    origin_id: str = ""  # Points to archetype item_id
    variation_kind: Optional[str] = None  # For unique items
```

**Verification**:
```bash
python -c "from src.schema.models import MenuItem; item = MenuItem(id='t', name='t', description='t', protein='pork', noodle='rice_noodle', broth='pork_bone', price_range='$', origin_id='test', variation_kind='protein_swap'); print(hasattr(item, 'origin_id'), hasattr(item, 'variation_kind'))"
# Output: True, True
```

---

### C1.2: Define allowed variation_kind values

**Location**: `src/schema/models.py` (line ~72)

**Proof**:
- ✅ Created `ALLOWED_VARIATIONS` constant
- ✅ Added validator for `variation_kind` field

**Code**:
```python
# Allowed variation kinds for menu items
ALLOWED_VARIATIONS = ["protein_swap", "noodle_swap", "broth_twist", "signature_topping", "custom_modifier"]

# In MenuItem class:
@field_validator("variation_kind")
@classmethod
def _vk(cls, v: Optional[str]) -> Optional[str]:
    if v is not None and v not in ALLOWED_VARIATIONS:
        raise ValueError(f"variation_kind must be one of {ALLOWED_VARIATIONS} or None")
    return v
```

**Verification**:
```bash
python -c "from src.schema.models import ALLOWED_VARIATIONS; print(ALLOWED_VARIATIONS)"
# Output: ['protein_swap', 'noodle_swap', 'broth_twist', 'signature_topping', 'custom_modifier']
```

---

### B1.2: Update taxonomy loader to read signature_modifiers

**Location**: `src/synth/menu_generator.py` (lines ~24-41)

**Proof**:
- ✅ Updated `load_taxonomy()` to load `menu_archetypes`
- ✅ Updated `Taxonomy` dataclass to include `menu_archetypes` field

**Code**:
```python
@dataclass
class Taxonomy:
    # ... existing fields ...
    menu_archetypes: Dict[str, Dict] = None  # NEW

def load_taxonomy(config: Dict) -> Taxonomy:
    # Load menu archetypes if present
    menu_archetypes_dict = {}
    if "menu_archetypes" in config:
        for archetype in config["menu_archetypes"]:
            menu_archetypes_dict[archetype["id"]] = archetype
    
    return Taxonomy(
        # ... existing fields ...
        menu_archetypes=menu_archetypes_dict,  # NEW
        # ...
    )
```

**Verification**:
```bash
python -c "from src.synth.menu_generator import load_taxonomy; from src.config.loader import load_yaml; config = load_yaml('configs/taxonomy.yaml'); tax = load_taxonomy(config); print(tax.menu_archetypes is not None, len(tax.menu_archetypes))"
# Output: True, 3
```

---

### B1.3: Update shop generation to use signature_modifiers

**Location**: `src/synth/generate.py` (line ~135)

**Proof**:
- ✅ Updated `ShopModifiers` instantiation to include `signature_modifiers` from taxonomy

**Code**:
```python
modifiers = ShopModifiers(
    themes=theme_data.get("themes", []),
    specialties=theme_data.get("specialties", []),
    signature_modifiers=theme_data.get("signature_modifiers", []),  # NEW
    unique_traits={}
)
```

**Verification**:
```bash
python -c "from src.synth.generate import generate_shop; from random import Random; from src.config.loader import load_yaml; from src.synth.menu_generator import load_taxonomy; rng = Random(42); tax_config = load_yaml('configs/taxonomy.yaml'); tax = load_taxonomy(tax_config); shop = generate_shop(rng, 'Bamboo Cart #1', 'Bangkok', 'Siam', {}, tax); print(len(shop.modifiers.signature_modifiers) > 0)"
# Output: True
```

---

### B2.1: Improve extract_name_theme() function ✅ COMPLETE

**Location**: `src/synth/menu_generator.py` (lines ~43-65)

**Proof**:
- ✅ Function accepts `patterns: Optional[Dict[str, Dict]] = None` parameter
- ✅ Tokenizes shop name (splits by space, removes '#', numbers)
- ✅ Matches tokens against patterns dict keys (sorted for determinism)
- ✅ Handles multiple matches deterministically (sorted pattern keys, first match)
- ✅ Updated call site in `generate.py` to pass `taxonomy.shop_modifiers`

**Code**:
```python
def extract_name_theme(shop_name: str, patterns: Optional[Dict[str, Dict]] = None) -> str:
    """
    Extract theme from shop name deterministically (e.g., 'Bamboo Cart #9' -> 'Bamboo').
    """
    # Tokenize shop name (split by space, remove '#', numbers, etc.)
    tokens = shop_name.split()
    cleaned_tokens = [t.strip('#').rstrip('0123456789').strip() for t in tokens]
    
    # If patterns dict provided, use it for matching
    if patterns:
        # Match tokens against pattern keys (sorted for determinism)
        pattern_keys = sorted(patterns.keys())
        for token in cleaned_tokens:
            for pattern_key in pattern_keys:
                if pattern_key.lower() in token.lower() or token.lower() in pattern_key.lower():
                    return pattern_key
    
    # Fallback: hardcoded pattern list (for backward compatibility)
    # ...
```

**Verification**:
```bash
python -c "from src.synth.menu_generator import extract_name_theme; from src.config.loader import load_yaml; from src.synth.menu_generator import load_taxonomy; config = load_yaml('configs/taxonomy.yaml'); tax = load_taxonomy(config); print(extract_name_theme('Bamboo Cart #9', tax.shop_modifiers))"
# Output: Bamboo
```

---

### C2.1 & C2.2: Create archetype selection function and define rules

**Location**: `src/synth/archetype_selector.py` (entire file)

**Proof**:
- ✅ Created new file `src/synth/archetype_selector.py`
- ✅ Implemented `select_archetype()` function
- ✅ Defined selection rules:
  - High tourist_density → "tourist_classics"
  - Vegetarian themes/specialties → "vegetarian_focus"
  - Bamboo/herbal themes → "tourist_classics"
  - Default: deterministic selection based on traits

**Code**:
```python
def select_archetype(
    rng: Random,
    shop_traits: Dict[str, int],
    shop_modifiers: "ShopModifiers",
    taxonomy
) -> Optional[str]:
    # Selection logic with rules as specified
    # ...
```

**Verification**:
```bash
python -c "from src.synth.archetype_selector import select_archetype; from src.schema.models import ShopModifiers; from random import Random; from src.config.loader import load_yaml; from src.synth.menu_generator import load_taxonomy; rng = Random(42); config = load_yaml('configs/taxonomy.yaml'); tax = load_taxonomy(config); modifiers = ShopModifiers(themes=['vegetarian'], specialties=[]); traits = {'tourist_density': 80}; print(select_archetype(rng, traits, modifiers, tax))"
# Output: vegetarian_focus
```

---

## Summary

| Task | Status | Notes |
|------|--------|-------|
| A1.4 | ✅ Complete | 3 archetypes with 8 items each |
| A1.5 | ✅ Complete | All patterns have signature_modifiers, 3 new patterns added |
| B1.1 | ✅ Complete | ShopModifiers model updated |
| C1.1 | ✅ Complete | MenuItem model updated with origin_id and variation_kind |
| C1.2 | ✅ Complete | ALLOWED_VARIATIONS constant and validator |
| B1.2 | ✅ Complete | Taxonomy loader reads menu_archetypes |
| B1.3 | ✅ Complete | Shop generation populates signature_modifiers |
| B2.1 | ✅ Complete | Function accepts patterns parameter, tokenizes names, matches deterministically |
| C2.1 | ✅ Complete | Archetype selector function created |
| C2.2 | ✅ Complete | Selection rules implemented |

**Total**: 10/10 P0 foundational tasks complete! ✅

---

## Next Steps

1. **Continue with remaining P0 tasks**: C1.3, C2.3, C3.1-C3.4 (menu generation refactoring)
