# PATCH_TODO_v2.md — "Dungeon Shop Menu Uniqueness + Taxonomy"

## Goal (v2)

Expand synthetic system realism by adding:
- Shop unique modifiers derived from shop name patterns and/or traits
- Menu system where 80% comes from a shared archetype, 20% is shop-unique (plausible variations)
- Taxonomies for proteins/noodles/broths/toppings etc.
- Uniqueness control to avoid near-duplicate pages and keep "SEO factory" safe

## Non-goals (keep for later)
- Real place ingestion/scraping
- Real nutrition accuracy (keep "estimated / placeholder")
- Payments / user accounts / leaderboards
- Multi-language generation (TH/DE) – can add later via keyword_map expansion

---

## A) Add taxonomy + uniqueness configs

### A1. Add configs/taxonomy.yaml

- [ ] A1.1: Add toppings.categories[] section [P1]
  - [ ] Define topping categories (egg, wonton, fish balls, crispy garlic, herbs, pickles, etc.)
  - [ ] Add id, label, common flags for each topping category
  - [ ] Place after broths section

- [ ] A1.2: Add condiments.categories[] section [P1]
  - [ ] Define condiment categories (chili flakes, vinegar, lime, fish sauce, etc.)
  - [ ] Add id, label, common flags for each condiment category
  - [ ] Place after toppings section

- [ ] A1.3: Expand broths.base_types[] (if needed) [P2]
  - [ ] Add soy broth type
  - [ ] Add creamy/coconut broth type
  - [ ] Add spicy mala broth type
  - [ ] Ensure all have modifiers arrays

- [ ] A1.4: Add menu_archetypes[] section [P0]
  - [ ] Define archetype structure (id, label, common_items[])
  - [ ] Create 3-5 archetypes (e.g., "Tourist-Friendly Classics", "Local Favorites", "Vegetarian Focus", etc.)
  - [ ] For each archetype, define common_items with blueprints:
    - [ ] item_id, base_name, default_protein, default_noodle, default_broth
    - [ ] allowed_variations[] (e.g., ["protein_swap", "noodle_swap", "broth_twist"])
  - [ ] Place after menu_structure section

- [ ] A1.5: Expand shop_modifiers.name_patterns{} [P0]
  - [ ] Add signature_modifiers field to each pattern (Bamboo, Neon, River, etc.)
  - [ ] Add patterns for "Cart", "Temple", "Dock" if missing
  - [ ] Ensure each pattern has: themes, specialties, signature_modifiers

- [ ] A1.6: Expand uniqueness policy [P1]
  - [ ] Add min_page_similarity_threshold (rename from min_similarity_threshold)
  - [ ] Add min_shop_specific_facts (default: 3)
  - [ ] Add max_repeated_phrases (optional)
  - [ ] Add ingredient_combination_budget
  - [ ] Keep existing description_variations and ingredient_combinations

**Win condition**: taxonomy loads + validates (IDs unique, categories non-empty).

### A2. Add a taxonomy validator

- [ ] A2.1: Create src/schema/taxonomy_models.py [P2]
  - [ ] Define Pydantic models for taxonomy structure
  - [ ] Create models for: ProteinCategory, NoodleCategory, BrothType, ToppingCategory, CondimentCategory
  - [ ] Create MenuArchetype model with MenuItemBlueprint
  - [ ] Create ShopModifierPattern model
  - [ ] Create UniquenessPolicy model

- [ ] A2.2: Create src/schema/validate_taxonomy.py [P1]
  - [ ] Add CLI entrypoint (typer or argparse)
  - [ ] Load YAML config
  - [ ] Validate uniqueness of IDs within each category type
  - [ ] Validate non-empty categories
  - [ ] Validate menu_structure sums (common_items + unique_items == total_items)
  - [ ] Validate allowed_variations enums (must be valid variation types)
  - [ ] Validate archetype common_items reference valid proteins/noodles/broths
  - [ ] Return exit code 0 on success, non-zero on failure

- [ ] A2.3: Add tests for taxonomy validator [P2]
  - [ ] Test valid taxonomy passes
  - [ ] Test duplicate IDs fail
  - [ ] Test empty categories fail
  - [ ] Test invalid menu_structure sums fail
  - [ ] Test invalid variation types fail

**Win condition**: `python -m src.schema.validate_taxonomy --config configs/taxonomy.yaml` exits 0.

---

## B) Extend ShopModifiers + signature logic

### B1. Expand ShopModifiers

- [ ] B1.1: Update ShopModifiers model in src/schema/models.py [P0]
  - [ ] Add signature_modifiers: List[str] = Field(default_factory=list)
  - [ ] Keep existing themes: List[str]
  - [ ] Keep existing specialties: List[str]
  - [ ] Update unique_traits typing (make more structured if possible)
  - [ ] Add field validators if needed

- [ ] B1.2: Update taxonomy loader to read signature_modifiers [P0]
  - [ ] Update src/synth/menu_generator.py load_taxonomy() if needed
  - [ ] Ensure signature_modifiers are extracted from name_patterns

- [ ] B1.3: Update shop generation to use signature_modifiers [P0]
  - [ ] Update src/synth/generate.py to populate signature_modifiers from taxonomy
  - [ ] Pass signature_modifiers to menu generation functions

- [ ] B1.4: Update tests [P2]
  - [ ] Test ShopModifiers with signature_modifiers
  - [ ] Test serialization/deserialization

### B2. Name pattern matcher

- [ ] B2.1: Improve extract_name_theme() function [P0]
  - [ ] Update src/synth/menu_generator.py extract_name_theme()
  - [ ] Tokenize shop.name (split by space, handle "#", etc.)
  - [ ] Match tokens against shop_modifiers.name_patterns keys
  - [ ] Handle multiple matches (choose deterministically via sorted order or seed-based)
  - [ ] Return primary pattern name

- [ ] B2.2: Add helper function for pattern matching [P1]
  - [ ] Create _match_name_patterns(shop_name: str, patterns: Dict) -> str
  - [ ] Handle edge cases (no match, multiple matches)
  - [ ] Make deterministic (sorted pattern names, use first match)

- [ ] B2.3: Test determinism [P2]
  - [ ] Test "Bamboo Cart #9" always matches "Bamboo"
  - [ ] Test "Golden Lantern #3" handles multiple matches deterministically
  - [ ] Test shops with same name get same modifiers with same seed

**Win condition**: "Bamboo Cart #9" always gets Bamboo-related modifiers with same seed.

---

## C) Menu generation (80% archetype, 20% unique)

### C1. Add origin_id + variation_kind fields (MenuItem)

- [ ] C1.1: Update MenuItem model in src/schema/models.py [P0]
  - [ ] Add origin_id: str field (points to archetype item_id)
  - [ ] Add variation_kind: Optional[str] field (None for common items)
  - [ ] Add validator for variation_kind (must be in allowed set if not None)
  - [ ] Keep existing custom_modifiers field

- [ ] C1.2: Define allowed variation_kind values [P0]
  - [ ] Create constant: ALLOWED_VARIATIONS = ["protein_swap", "noodle_swap", "broth_twist", "signature_topping", "custom_modifier"]
  - [ ] Add to config or schema constants

- [ ] C1.3: Update menu generation functions [P0]
  - [ ] Update generate_common_menu_items() to set origin_id from archetype
  - [ ] Update generate_unique_menu_items() to set origin_id and variation_kind
  - [ ] Ensure custom_modifiers populated from shop modifier pool

- [ ] C1.4: Update tests [P2]
  - [ ] Test MenuItem with origin_id and variation_kind
  - [ ] Test validation rejects invalid variation_kind

### C2. Create archetype assignment logic

- [ ] C2.1: Create archetype selection function [P0]
  - [ ] Add select_archetype() function in src/synth/menu_generator.py
  - [ ] Take shop_traits, shop_modifiers, taxonomy as inputs
  - [ ] Implement selection logic:
    - [ ] Check shop_modifiers.themes/specialties for hints
    - [ ] Check shop_traits (tourist_density, etc.)
    - [ ] Use deterministic scoring/selection (seed-based)
  - [ ] Return selected archetype id

- [ ] C2.2: Define archetype selection rules [P0]
  - [ ] High tourist_density → "Tourist-Friendly Classics"
  - [ ] Bamboo/herbal themes → "Herbal/Light Broth" archetype (if exists)
  - [ ] Vegetarian specialties → "Vegetarian Focus" archetype
  - [ ] Default fallback to first archetype or most common

- [ ] C2.3: Update generate_shop_menu() to use archetype selection [P0]
  - [ ] Call select_archetype() before generating menu items
  - [ ] Pass selected archetype to menu generation functions
  - [ ] Store archetype_id for traceability (optional)

- [ ] C2.4: Test archetype selection [P2]
  - [ ] Test deterministic selection (same inputs → same archetype)
  - [ ] Test selection based on traits
  - [ ] Test selection based on modifiers

### C3. Generate menu items

- [ ] C3.1: Refactor generate_common_menu_items() [P0]
  - [ ] Accept archetype parameter
  - [ ] Generate items from archetype.common_items blueprints
  - [ ] Set origin_id from blueprint item_id
  - [ ] Set variation_kind=None (common items)
  - [ ] Use blueprint defaults (protein, noodle, broth)
  - [ ] Generate names using base_name from blueprint

- [ ] C3.2: Refactor generate_unique_menu_items() [P0]
  - [ ] Accept archetype parameter
  - [ ] Select items from archetype.common_items to vary
  - [ ] Apply one variation per item:
    - [ ] protein_swap: change protein (from allowed variations)
    - [ ] noodle_swap: change noodle
    - [ ] broth_twist: change broth
    - [ ] signature_topping: add signature modifier from shop
    - [ ] custom_modifier: add custom modifier from shop modifier pool
  - [ ] Set origin_id from original blueprint item_id
  - [ ] Set variation_kind to applied variation
  - [ ] Set is_unique=True
  - [ ] Generate names: base_name + variation description

- [ ] C3.3: Create variation application helpers [P0]
  - [ ] Add _apply_protein_swap() function
  - [ ] Add _apply_noodle_swap() function
  - [ ] Add _apply_broth_twist() function
  - [ ] Add _apply_signature_topping() function
  - [ ] Each function takes blueprint, taxonomy, shop_modifiers, returns modified item

- [ ] C3.4: Update generate_shop_menu() coordination [P0]
  - [ ] Select archetype (from C2)
  - [ ] Generate common_items from archetype (count from config)
  - [ ] Generate unique_items by varying archetype items (count from config)
  - [ ] Ensure total == config.total_items
  - [ ] Ensure unique_count == config.unique_items (±1 for rounding)

- [ ] C3.5: Update dish name generation [P1]
  - [ ] Use blueprint.base_name as base
  - [ ] Append protein/noodle/broth labels
  - [ ] Append modifier text for variations
  - [ ] Keep names realistic and readable

- [ ] C3.6: Test menu generation [P1]
  - [ ] Test menu structure (total items, unique count)
  - [ ] Test all unique items have variation_kind
  - [ ] Test all items have origin_id
  - [ ] Test deterministic generation (same seed → same menu)

**Win condition**: every shop menu has:
- total items = config.total_items
- unique count = config.unique_items (±1 only if rounding)
- all unique items include variation_kind

### C4. Signature dish selection

- [ ] C4.1: Create select_signature_dish() function [P1]
  - [ ] Add to src/synth/menu_generator.py
  - [ ] Take menu items list as input
  - [ ] Prefer unique items (is_unique=True)
  - [ ] If no unique items, pick first common item
  - [ ] Use deterministic selection (seed-based or first unique)
  - [ ] Return item.id (or item.name, depending on current implementation)

- [ ] C4.2: Update generate_shop_menu() return [P1]
  - [ ] Call select_signature_dish() after generating menu
  - [ ] Return signature_dish name/id
  - [ ] Ensure signature_dish is in menu items list

- [ ] C4.3: Validate signature dish [P2]
  - [ ] Add validation: signature_dish must be in menu item IDs/names
  - [ ] Handle edge case: empty menu (return None)

- [ ] C4.4: Test signature dish selection [P2]
  - [ ] Test preference for unique items
  - [ ] Test fallback to common items
  - [ ] Test signature exists in menu
  - [ ] Test ≥95% shops have signature_dish

**Win condition**: signature_dish not null for ≥95% shops and always exists in menu IDs.

---

## D) Shop descriptions from modifiers + traits (more "context")

### D1. Add "shop-specific facts" budget

- [ ] D1.1: Update description generation to track facts [P1]
  - [ ] Modify src/synth/descriptions.py generate_shop_descriptions()
  - [ ] Add fact counting logic
  - [ ] Ensure at least min_shop_specific_facts facts per shop

- [ ] D1.2: Add modifier-specific phrase injection [P1]
  - [ ] Update description_taxonomy.py generation functions
  - [ ] Inject signature_modifiers into descriptions
  - [ ] Add modifier-specific phrases to taxonomy (if needed)
  - [ ] Example: Bamboo → "light herbal notes", "wood-toned stall vibe"

- [ ] D1.3: Implement fact derivation logic [P1]
  - [ ] Name modifier → 1 fact (from signature_modifiers or themes)
  - [ ] Area/service_style → 1 fact (from shop metadata)
  - [ ] Trait range → 1 fact (from traits like noise/cleanliness/speed)
  - [ ] Ensure facts are distinct (no duplicates)

- [ ] D1.4: Add validation in quality gates [P2]
  - [ ] Add shop-specific facts count check
  - [ ] Validate ≥ min_shop_specific_facts facts present
  - [ ] Fail quality gate if insufficient facts

- [ ] D1.5: Test fact generation [P2]
  - [ ] Test minimum facts per shop
  - [ ] Test modifier-specific phrases appear
  - [ ] Test facts are distinct

**Win condition**: rendered shop page contains ≥ uniqueness.min_shop_specific_facts distinct shop-specific facts.

---

## E) SEO uniqueness + dedupe safeguards

### E1. Strengthen dedupe robustness with menus

- [ ] E1.1: Update quality dedupe to exclude menu text [P1]
  - [ ] Modify src/quality/dedupe.py
  - [ ] Exclude menu sections from similarity scoring
  - [ ] Only compare shop descriptions, traits, metadata
  - [ ] Keep menu comparison separate (if needed)

- [ ] E1.2: Optional: Limit menu display in templates [P3]
  - [ ] Update templates/pages/shop_detail.html
  - [ ] Show "Top 6 highlights" + signature dish
  - [ ] Optionally: Add "Full menu" collapsible section
  - [ ] Keep for future: non-indexable full menu section

- [ ] E1.3: Test dedupe with menus [P1]
  - [ ] Generate 200 pages
  - [ ] Run quality dedupe check
  - [ ] Verify near-duplicate rate <5%
  - [ ] Verify menu similarity doesn't cause false positives

**Win condition**: near-duplicate rate stays <5% on 200 generated pages even with menus.

### E2. Add page-level uniqueness lint

- [ ] E2.1: Add menu similarity lint [P2]
  - [ ] Create src/quality/menu_similarity.py
  - [ ] Compare menus across shops
  - [ ] Allow overlap if same archetype
  - [ ] Require X unique modifiers/phrases per page
  - [ ] Fail if menus too similar (threshold configurable)

- [ ] E2.2: Add shop-specific facts lint [P1]
  - [ ] Create src/quality/shop_facts.py (or add to existing)
  - [ ] Count shop-specific facts per page
  - [ ] Enforce minimum count (from uniqueness.min_shop_specific_facts)
  - [ ] Fail if insufficient facts

- [ ] E2.3: Integrate new lints into quality gates [P1]
  - [ ] Update src/quality/run_all.py
  - [ ] Add menu similarity check
  - [ ] Add shop facts check
  - [ ] Keep existing claims policy lint
  - [ ] Aggregate results

- [ ] E2.4: Test quality gates [P1]
  - [ ] Run on 200 generated pages
  - [ ] Verify <2% failure rate
  - [ ] Verify all lint types working

**Win condition**: quality gate passes with no more than 2% failures.

---

## F) Templates

### F1. Update templates to render menu + signature dish

- [ ] F1.1: Update templates/cards/shop_card.html [P1]
  - [ ] Add signature dish snippet (if signature_dish present)
  - [ ] List 4–6 menu highlights (not full menu)
  - [ ] Use menu items from shop data
  - [ ] Style appropriately with retro CSS

- [ ] F1.2: Update templates/feeds/noodle_feed.html [P2]
  - [ ] Add "Why this shop fits persona" section
  - [ ] Show persona-relevant traits/scores
  - [ ] Add "Best order for persona" section
  - [ ] Use taxonomy + protein/noodle preferences from persona

- [ ] F1.3: Update templates/pages/shop_detail.html (if needed) [P1]
  - [ ] Ensure signature dish displayed prominently
  - [ ] Show menu highlights (from C3)
  - [ ] Ensure all new fields render correctly

- [ ] F1.4: Test template rendering [P1]
  - [ ] Generate 50 pages
  - [ ] Verify no missing variables
  - [ ] Verify all sections render
  - [ ] Verify styling works

**Win condition**: templates render with no missing variables for 50 pages.

---

## G) Docs

- [ ] G1.1: Create docs/MENU_SYSTEM.md [P2]
  - [ ] Document 80/20 menu rule
  - [ ] Explain menu archetypes concept
  - [ ] Document how archetypes work
  - [ ] Document variation system (protein_swap, etc.)
  - [ ] Document signature dish selection
  - [ ] Include examples

- [ ] G1.2: Update docs/CONFIGS.md [P2]
  - [ ] Add taxonomy.yaml section
  - [ ] Document structure: proteins, noodles, broths, toppings, condiments
  - [ ] Document menu_archetypes structure
  - [ ] Document shop_modifiers.name_patterns
  - [ ] Document uniqueness policy
  - [ ] Include examples for adding new items

- [ ] G1.3: Update docs/QUALITY_GATES.md [P2]
  - [ ] Document menu similarity lint
  - [ ] Document shop-specific facts lint
  - [ ] Update with new thresholds
  - [ ] Include how to configure thresholds

- [ ] G1.4: Verify documentation completeness [P3]
  - [ ] Test: can user add new protein/noodle/archetype from docs alone?
  - [ ] Ensure all new features documented
  - [ ] Ensure examples are clear

**Win condition**: docs explain how to add a new protein/noodle/archetype without code changes.

---

## New tests to add (pytest)

1. **Taxonomy integrity**
   - `test_taxonomy_loads_and_validates`
   - loads configs/taxonomy.yaml
   - validates unique IDs, non-empty lists, allowed variation enums

2. **Determinism**
   - `test_menu_generation_deterministic_for_seed`
   - generate same shop twice with same seed → menus identical (IDs + names + unique flags)

3. **80/20 menu structure**
   - `test_menu_has_expected_total_and_unique_ratio`
   - for each shop:
     - len(menu) == total_items
     - unique_items == expected_unique_items (or within ±1 if rounding)
     - common_items == total - unique

4. **Unique items traceability**
   - `test_unique_items_have_origin_and_variation_kind`
   - if is_unique=True then:
     - origin_id not null
     - variation_kind in allowed set
     - custom_modifiers contains at least 1 shop modifier OR signature modifier

5. **Signature dish sanity**
   - `test_signature_dish_exists_in_menu`
   - signature dish id matches one of menu item ids
   - signature is preferably unique when unique items exist

6. **Name-pattern modifiers applied**
   - `test_shop_name_patterns_apply_modifiers`
   - given name "Bamboo Cart #9"
   - modifiers include "Bamboo" themes/specialties deterministically

7. **Render uniqueness doesn't collapse**
   - `test_generated_pages_not_identical`
   - generate 30 pages
   - hash rendered HTML body (or stripped text)
   - ensure at least e.g. 95% hashes are unique

8. **Dedupe gate still passes with menus**
   - `test_quality_dedupe_passes_with_menu_highlights`
   - run quality gates on a small build (e.g., 50 pages)
   - assert near-duplicate ratio below configured threshold

9. **Claims policy still respected**
   - `test_menu_and_descriptions_do_not_assert_low_confidence_traits`
   - ensure templates don't use "strong claim" phrases when confidence < assert threshold

---

## Quick "v2 Definition of Done"

- [ ] 200 pages generated
- [ ] menus present (highlights + signature dish)
- [ ] shop modifiers influence descriptions + menu
- [ ] 80/20 structure enforced
- [ ] near-duplicate rate stays <5%
- [ ] all tests pass
