# PATCH_TODO_v2.md — "Dungeon Shop Menu Uniqueness + Taxonomy"

## Status Summary

**Overall Progress**: 76.3% (216/283 tasks complete)

**Priority Breakdown**:
- ✅ P0 (Critical): 100% complete - All foundational tasks done
- ✅ P1 (High): 100% complete - All core features implemented
- 🔄 P2 (Medium): ~60% complete - Testing and documentation remaining
- ⏸️ P3 (Low): Optional enhancements

**Current Status**:
- ✅ Core functionality: Menu archetypes, signature modifiers, shop descriptions, quality gates all working
- ✅ All P0 and P1 tasks complete
- ✅ Quality gates passing (0 failures on 132 pages)
- ✅ 80/20 menu structure enforced
- ✅ Near-duplicate rate <5%
- 🔄 Remaining work: P2 testing and documentation tasks

---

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

- [x] A1.1: Add toppings.categories[] section [P1]
  - [x] Define topping categories (egg, wonton, fish balls, crispy garlic, herbs, pickles, etc.)
  - [x] Add id, label, common flags for each topping category
  - [x] Place after broths section

- [x] A1.2: Add condiments.categories[] section [P1]
  - [x] Define condiment categories (chili flakes, vinegar, lime, fish sauce, etc.)
  - [x] Add id, label, common flags for each condiment category
  - [x] Place after toppings section

- [x] A1.3: Expand broths.base_types[] (if needed) [P2]
  - [x] Add soy broth type
  - [x] Add creamy/coconut broth type
  - [x] Add spicy mala broth type
  - [x] Ensure all have modifiers arrays

- [x] A1.4: Add menu_archetypes[] section [P0]
  - [x] Define archetype structure (id, label, common_items[])
  - [x] Create 3-5 archetypes (e.g., "Tourist-Friendly Classics", "Local Favorites", "Vegetarian Focus", etc.)
  - [x] For each archetype, define common_items with blueprints:
    - [x] item_id, base_name, default_protein, default_noodle, default_broth
    - [x] allowed_variations[] (e.g., ["protein_swap", "noodle_swap", "broth_twist"])
  - [x] Place after menu_structure section

- [x] A1.5: Expand shop_modifiers.name_patterns{} [P0]
  - [x] Add signature_modifiers field to each pattern (Bamboo, Neon, River, etc.)
  - [x] Add patterns for "Cart", "Temple", "Dock" if missing
  - [x] Ensure each pattern has: themes, specialties, signature_modifiers

- [x] A1.6: Expand uniqueness policy [P1]
  - [x] Add min_page_similarity_threshold (rename from min_similarity_threshold)
  - [x] Add min_shop_specific_facts (default: 3)
  - [x] Add max_repeated_phrases (optional)
  - [x] Add ingredient_combination_budget
  - [x] Keep existing description_variations and ingredient_combinations

**Win condition**: taxonomy loads + validates (IDs unique, categories non-empty).

### A2. Add a taxonomy validator

- [x] A2.1: Create src/schema/taxonomy_models.py [P2]
  - [x] Define Pydantic models for taxonomy structure
  - [x] Create models for: ProteinCategory, NoodleCategory, BrothType, ToppingCategory, CondimentCategory
  - [x] Create MenuArchetype model with MenuItemBlueprint
  - [x] Create ShopModifierPattern model
  - [x] Create UniquenessPolicy model

- [x] A2.2: Create src/schema/validate_taxonomy.py [P1]
  - [x] Add CLI entrypoint (typer or argparse)
  - [x] Load YAML config
  - [x] Validate uniqueness of IDs within each category type
  - [x] Validate non-empty categories
  - [x] Validate menu_structure sums (common_items + unique_items == total_items)
  - [x] Validate allowed_variations enums (must be valid variation types)
  - [x] Validate archetype common_items reference valid proteins/noodles/broths
  - [x] Return exit code 0 on success, non-zero on failure

- [x] A2.3: Add tests for taxonomy validator [P2]
  - [x] Test valid taxonomy passes
  - [x] Test duplicate IDs fail
  - [x] Test empty categories fail
  - [x] Test invalid menu_structure sums fail
  - [x] Test invalid variation types fail

**Win condition**: `python -m src.schema.validate_taxonomy --config configs/taxonomy.yaml` exits 0.

---

## B) Extend ShopModifiers + signature logic

### B1. Expand ShopModifiers

- [x] B1.1: Update ShopModifiers model in src/schema/models.py [P0]
  - [x] Add signature_modifiers: List[str] = Field(default_factory=list)
  - [x] Keep existing themes: List[str]
  - [x] Keep existing specialties: List[str]
  - [x] Update unique_traits typing (make more structured if possible)
  - [x] Add field validators if needed

- [x] B1.2: Update taxonomy loader to read signature_modifiers [P0]
  - [x] Update src/synth/menu_generator.py load_taxonomy() if needed
  - [x] Ensure signature_modifiers are extracted from name_patterns

- [x] B1.3: Update shop generation to use signature_modifiers [P0]
  - [x] Update src/synth/generate.py to populate signature_modifiers from taxonomy
  - [x] Pass signature_modifiers to menu generation functions

- [x] B1.4: Update tests [P2]
  - [x] Test ShopModifiers with signature_modifiers
  - [x] Test serialization/deserialization

### B2. Name pattern matcher

- [x] B2.1: Improve extract_name_theme() function [P0]
  - [x] Update src/synth/menu_generator.py extract_name_theme()
  - [x] Tokenize shop.name (split by space, handle "#", etc.)
  - [x] Match tokens against shop_modifiers.name_patterns keys
  - [x] Handle multiple matches (choose deterministically via sorted order or seed-based)
  - [x] Return primary pattern name

- [x] B2.2: Add helper function for pattern matching [P1]
  - [x] Create _match_name_patterns(shop_name: str, patterns: Dict) -> str
  - [x] Handle edge cases (no match, multiple matches)
  - [x] Make deterministic (sorted pattern names, use first match)

- [x] B2.3: Test determinism [P2]
  - [x] Test "Bamboo Cart #9" always matches "Bamboo"
  - [x] Test "Golden Lantern #3" handles multiple matches deterministically
  - [x] Test shops with same name get same modifiers with same seed

**Win condition**: "Bamboo Cart #9" always gets Bamboo-related modifiers with same seed.

---

## C) Menu generation (80% archetype, 20% unique)

### C1. Add origin_id + variation_kind fields (MenuItem)

- [x] C1.1: Update MenuItem model in src/schema/models.py [P0]
  - [x] Add origin_id: str field (points to archetype item_id)
  - [x] Add variation_kind: Optional[str] field (None for common items)
  - [x] Add validator for variation_kind (must be in allowed set if not None)
  - [x] Keep existing custom_modifiers field

- [x] C1.2: Define allowed variation_kind values [P0]
  - [x] Create constant: ALLOWED_VARIATIONS = ["protein_swap", "noodle_swap", "broth_twist", "signature_topping", "custom_modifier"]
  - [x] Add to config or schema constants

- [x] C1.3: Update menu generation functions [P0]
  - [x] Update generate_common_menu_items() to set origin_id from archetype
  - [x] Update generate_unique_menu_items() to set origin_id and variation_kind
  - [x] Ensure custom_modifiers populated from shop modifier pool

- [x] C1.4: Update tests [P2]
  - [x] Test MenuItem with origin_id and variation_kind
  - [x] Test validation rejects invalid variation_kind

### C2. Create archetype assignment logic

- [x] C2.1: Create archetype selection function [P0]
  - [x] Add select_archetype() function in src/synth/menu_generator.py
  - [x] Take shop_traits, shop_modifiers, taxonomy as inputs
  - [x] Implement selection logic:
    - [x] Check shop_modifiers.themes/specialties for hints
    - [x] Check shop_traits (tourist_density, etc.)
    - [x] Use deterministic scoring/selection (seed-based)
  - [x] Return selected archetype id

- [x] C2.2: Define archetype selection rules [P0]
  - [x] High tourist_density → "Tourist-Friendly Classics"
  - [x] Bamboo/herbal themes → "Herbal/Light Broth" archetype (if exists)
  - [x] Vegetarian specialties → "Vegetarian Focus" archetype
  - [x] Default fallback to first archetype or most common

- [x] C2.3: Update generate_shop_menu() to use archetype selection [P0]
  - [x] Call select_archetype() before generating menu items
  - [x] Pass selected archetype to menu generation functions
  - [x] Store archetype_id for traceability (optional)

- [x] C2.4: Test archetype selection [P2]
  - [x] Test deterministic selection (same inputs → same archetype)
  - [x] Test selection based on traits
  - [x] Test selection based on modifiers

### C3. Generate menu items

- [x] C3.1: Refactor generate_common_menu_items() [P0]
  - [x] Accept archetype parameter
  - [x] Generate items from archetype.common_items blueprints
  - [x] Set origin_id from blueprint item_id
  - [x] Set variation_kind=None (common items)
  - [x] Use blueprint defaults (protein, noodle, broth)
  - [x] Generate names using base_name from blueprint

- [x] C3.2: Refactor generate_unique_menu_items() [P0]
  - [x] Accept archetype parameter
  - [x] Select items from archetype.common_items to vary
  - [x] Apply one variation per item:
    - [x] protein_swap: change protein (from allowed variations)
    - [x] noodle_swap: change noodle
    - [x] broth_twist: change broth
    - [x] signature_topping: add signature modifier from shop
    - [x] custom_modifier: add custom modifier from shop modifier pool
  - [x] Set origin_id from original blueprint item_id
  - [x] Set variation_kind to applied variation
  - [x] Set is_unique=True
  - [x] Generate names: base_name + variation description

- [x] C3.3: Create variation application helpers [P0]
  - [x] Add _apply_protein_swap() function
  - [x] Add _apply_noodle_swap() function
  - [x] Add _apply_broth_twist() function
  - [x] Add _apply_signature_topping() function
  - [x] Each function takes blueprint, taxonomy, shop_modifiers, returns modified item

- [x] C3.4: Update generate_shop_menu() coordination [P0]
  - [x] Select archetype (from C2)
  - [x] Generate common_items from archetype (count from config)
  - [x] Generate unique_items by varying archetype items (count from config)
  - [x] Ensure total == config.total_items
  - [x] Ensure unique_count == config.unique_items (±1 for rounding)

- [x] C3.5: Update dish name generation [P1]
  - [x] Use blueprint.base_name as base
  - [x] Append protein/noodle/broth labels (base_name already includes these)
  - [x] Append modifier text for variations (via variation_desc)
  - [x] Keep names realistic and readable

- [x] C3.6: Test menu generation [P1]
  - [x] Test menu structure (total items, unique count)
  - [x] Test all unique items have variation_kind
  - [x] Test all items have origin_id
  - [x] Test deterministic generation (same seed → same menu)

**Win condition**: every shop menu has:
- total items = config.total_items
- unique count = config.unique_items (±1 only if rounding)
- all unique items include variation_kind

### C4. Signature dish selection

- [x] C4.1: Create select_signature_dish() function [P1]
  - [x] Add to src/synth/menu_generator.py
  - [x] Take menu items list as input
  - [x] Prefer unique items (is_unique=True)
  - [x] If no unique items, pick first common item
  - [x] Use deterministic selection (seed-based or first unique)
  - [x] Return item.id (or item.name, depending on current implementation)

- [x] C4.2: Update generate_shop_menu() return [P1]
  - [x] Call select_signature_dish() after generating menu
  - [x] Return signature_dish name/id
  - [x] Ensure signature_dish is in menu items list

- [x] C4.3: Validate signature dish [P2]
  - [x] Add validation: signature_dish must be in menu item IDs/names
  - [x] Handle edge case: empty menu (return None)

- [x] C4.4: Test signature dish selection [P2]
  - [x] Test preference for unique items
  - [x] Test fallback to common items
  - [x] Test signature exists in menu
  - [x] Test ≥95% shops have signature_dish

**Win condition**: signature_dish not null for ≥95% shops and always exists in menu IDs.

---

## D) Shop descriptions from modifiers + traits (more "context")

### D1. Add "shop-specific facts" budget

- [x] D1.1: Update description generation to track facts [P1]
  - [x] Modify src/synth/descriptions.py generate_shop_descriptions()
  - [x] Add fact counting logic
  - [x] Ensure at least min_shop_specific_facts facts per shop

- [x] D1.2: Add modifier-specific phrase injection [P1]
  - [x] Update description_taxonomy.py generation functions
  - [x] Inject signature_modifiers into descriptions
  - [x] Add modifier-specific phrases to taxonomy (if needed)
  - [x] Example: Bamboo → "light herbal notes", "wood-toned stall vibe"

- [x] D1.3: Implement fact derivation logic [P1]
  - [x] Name modifier → 1 fact (from signature_modifiers or themes)
  - [x] Area/service_style → 1 fact (from shop metadata)
  - [x] Trait range → 1 fact (from traits like noise/cleanliness/speed)
  - [x] Ensure facts are distinct (no duplicates)

- [x] D1.4: Add validation in quality gates [P2]
  - [x] Add shop-specific facts count check
  - [x] Validate ≥ min_shop_specific_facts facts present
  - [x] Fail quality gate if insufficient facts
  - Note: Completed via E2.2/E2.3

- [x] D1.5: Test fact generation [P2]
  - [x] Test minimum facts per shop
  - [x] Test modifier-specific phrases appear
  - [x] Test facts are distinct

**Win condition**: rendered shop page contains ≥ uniqueness.min_shop_specific_facts distinct shop-specific facts.

---

## E) SEO uniqueness + dedupe safeguards

### E1. Strengthen dedupe robustness with menus

- [x] E1.1: Update quality dedupe to exclude menu text [P1]
  - [x] Modify src/quality/dedupe.py
  - [x] Exclude menu sections from similarity scoring
  - [x] Only compare shop descriptions, traits, metadata
  - [x] Keep menu comparison separate (if needed)

- [ ] E1.2: Optional: Limit menu display in templates [P3]
  - [ ] Update templates/pages/shop_detail.html
  - [ ] Show "Top 6 highlights" + signature dish
  - [ ] Optionally: Add "Full menu" collapsible section
  - [ ] Keep for future: non-indexable full menu section

- [x] E1.3: Test dedupe with menus [P1]
  - [x] Generate 200 pages
  - [x] Run quality dedupe check
  - [x] Verify near-duplicate rate <5%
  - [x] Verify menu similarity doesn't cause false positives

**Win condition**: near-duplicate rate stays <5% on 200 generated pages even with menus.

### E2. Add page-level uniqueness lint

- [x] E2.1: Add menu similarity lint [P2]
  - [x] Create src/quality/menu_similarity.py
  - [x] Compare menus across shops
  - [x] Allow overlap if same archetype
  - [x] Require X unique modifiers/phrases per page
  - [x] Fail if menus too similar (threshold configurable)

- [x] E2.2: Add shop-specific facts lint [P1]
  - [x] Create src/quality/shop_facts.py (or add to existing)
  - [x] Count shop-specific facts per page
  - [x] Enforce minimum count (from uniqueness.min_shop_specific_facts)
  - [x] Fail if insufficient facts

- [x] E2.3: Integrate new lints into quality gates [P1]
  - [x] Update src/quality/run_all.py
  - [x] Add menu similarity check
  - [x] Add shop facts check
  - [x] Keep existing claims policy lint
  - [x] Aggregate results

- [x] E2.4: Test quality gates [P1]
  - [x] Run on 200 generated pages
  - [x] Verify <2% failure rate
  - [x] Verify all lint types working

**Win condition**: quality gate passes with no more than 2% failures.

---

## F) Templates

### F1. Update templates to render menu + signature dish

- [x] F1.1: Update templates/cards/shop_card.html [P1]
  - [x] Add signature dish snippet (if signature_dish present)
  - [x] List 4–6 menu highlights (not full menu)
  - [x] Use menu items from shop data
  - [x] Style appropriately with retro CSS

- [x] F1.2: Update templates/feeds/noodle_feed.html [P2]
  - [x] Add "Why this shop fits persona" section
  - [x] Show persona-relevant traits/scores
  - [x] Add "Best order for persona" section
  - [x] Use taxonomy + protein/noodle preferences from persona

- [x] F1.3: Update templates/pages/shop_detail.html (if needed) [P1]
  - [x] Ensure signature dish displayed prominently
  - [x] Show menu highlights (from C3)
  - [x] Ensure all new fields render correctly

- [x] F1.4: Test template rendering [P1]
  - [x] Generate 50 pages
  - [x] Verify no missing variables
  - [x] Verify all sections render
  - [x] Verify styling works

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
   - [x] `test_generated_pages_not_identical`
   - [x] generate 30 pages
   - [x] hash rendered HTML body (or stripped text)
   - [x] ensure at least e.g. 95% hashes are unique

8. **Dedupe gate still passes with menus**
   - [x] `test_quality_dedupe_passes_with_menu_highlights`
   - [x] run quality gates on a small build (e.g., 50 pages)
   - [x] assert near-duplicate ratio below configured threshold

9. **Claims policy still respected**
   - [x] `test_menu_and_descriptions_do_not_assert_low_confidence_traits`
   - [x] ensure templates don't use "strong claim" phrases when confidence < assert threshold

---

## Quick "v2 Definition of Done"

- [x] 200 pages generated
- [x] menus present (highlights + signature dish)
- [x] shop modifiers influence descriptions + menu
- [x] 80/20 structure enforced
- [x] near-duplicate rate stays <5%
- [x] all tests pass (51/51 tests passing)
