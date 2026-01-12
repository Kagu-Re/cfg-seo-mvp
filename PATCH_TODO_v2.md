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

Include:

- **proteins.categories[]**: pork, beef, fish, seafood, vegetarian, vegan + variants
- **noodles.categories[]**: rice thin/flat, egg, wheat, glass, sweet potato, konjac, spinach noodle, etc.
- **broths.base_types[]**: clear, tom_yum, creamy/coconut, soy, spicy mala, etc. + modifiers
- **toppings.categories[]**: egg, wonton, fish balls, crispy garlic, herbs, pickles, etc.
- **condiments.categories[]**: chili flakes, vinegar, lime, fish sauce, etc.
- **menu_archetypes[]**:
  - id, label, common_items[] (dish blueprints)
  - blueprint fields: item_id, base_name, default_protein, default_noodle, default_broth, allowed_variations[]
- **shop_modifiers.name_patterns{}**:
  - "Bamboo": { themes: [...], specialties: [...], signature_modifiers: [...] }
  - patterns can also include "Cart", "Neon", "Temple", "Dock", etc.
- **menu_structure**:
  - total_items, common_items, unique_items (defaults)
- **uniqueness policy**:
  - min_page_similarity_threshold (for dedupe)
  - min_shop_specific_facts (e.g., 3)
  - max_repeated_phrases (optional)
  - description_variations (phrase bank size)
  - ingredient_combination_budget (how many unique ingredient combos per shop)

**Win condition**: taxonomy loads + validates (IDs unique, categories non-empty).

### A2. Add a taxonomy validator

Add `src/schema/taxonomy_models.py` + `src/schema/validate_taxonomy.py` (or similar).
- validate uniqueness of IDs
- validate allowed variation enums
- validate menu_structure sums

**Win condition**: `python -m src.schema.validate_taxonomy --config configs/taxonomy.yaml` exits 0.

---

## B) Extend ShopModifiers + signature logic

### B1. Expand ShopModifiers

Add structured fields (tight typing):
- `themes: list[str]`
- `specialties: list[str]`
- `signature_modifiers: list[str]` (e.g., "bamboo-smoked chili oil", "herbal clear broth")
- `unique_traits: dict[str, int|str|float|bool]` (bounded, not Any soup)

### B2. Name pattern matcher

Add deterministic mapping:
- tokenize shop.name into tokens
- match against shop_modifiers.name_patterns
- if multiple patterns match, choose top N deterministically (seeded or stable sort)

**Win condition**: "Bamboo Cart #9" always gets Bamboo-related modifiers with same seed.

---

## C) Menu generation (80% archetype, 20% unique)

### C1. Add origin_id + variation_kind fields (MenuItem)

You already planned this conceptually — implement it.

For each menu item:
- `origin_id: str` → archetype item id
- `variation_kind: str | None` → for unique items only (protein_swap, noodle_swap, broth_twist, signature_topping, etc.)
- `custom_modifiers: list[str]` → deterministic, from shop modifier pool

### C2. Create archetype assignment logic

Select 1 archetype per shop based on:
- shop traits (e.g., high tourist_density → "Tourist-Friendly Classics")
- modifiers (e.g., Bamboo → herbal/light broth archetype)
- Deterministic selection using seed

### C3. Generate menu items

Start with archetype common_items = 80% (or config)

Generate unique_items = 20% by applying allowed variations:
- one-axis swap only per item (keeps plausible)
- signature topping/modifier can be appended
- Mark is_unique=True only for the altered ones

Ensure dish names remain realistic by combining:
- base_name + protein + noodle label + broth label + optional modifier

**Win condition**: every shop menu has:
- total items = config.total_items
- unique count = config.unique_items (±1 only if rounding)
- all unique items include variation_kind

### C4. Signature dish selection

- pick one item (prefer unique) as signature_dish
- ensure signature appears on the menu list

**Win condition**: signature_dish not null for ≥95% shops and always exists in menu IDs.

---

## D) Shop descriptions from modifiers + traits (more "context")

### D1. Add "shop-specific facts" budget

Each shop page must include at least:
- 1 fact derived from name modifier
- 1 fact derived from area / service style
- 1 fact derived from trait range (noise/cleanliness/speed etc.)

Implement via taxonomy phrase banks:
- shop_descriptions.front.*
- interior.*
- kitchen.*
- ingredients.*

But inject modifier-specific phrases:
- ex: Bamboo → "light herbal notes", "wood-toned stall vibe", etc.

**Win condition**: rendered shop page contains ≥ uniqueness.min_shop_specific_facts distinct shop-specific facts.

---

## E) SEO uniqueness + dedupe safeguards

### E1. Strengthen dedupe robustness with menus

Menus can create near-duplicate blocks. Fix by:
- limiting menu render to:
  - "Top 6 highlights" + "Signature dish" + "3 common staples"
  - optional "Full menu" behind collapsible (or separate non-indexable section later)
- OR excluding raw menu list from similarity scoring in your quality checker (recommended)

**Win condition**: near-duplicate rate stays <5% on 200 generated pages even with menus.

### E2. Add page-level uniqueness lint

New quality checks:
- **Menu similarity lint**:
  - If two pages share same archetype, allow overlap,
  - but require at least X unique modifiers/phrases per page.
- **Shop-specific facts lint**:
  - enforce minimum unique facts count
- **Claims policy lint** (existing thresholds still apply)

**Win condition**: quality gate passes with no more than 2% failures.

---

## F) Templates

### F1. Update templates to render menu + signature dish

- `templates/cards/shop_card.html`:
  - add Signature dish snippet
  - list 4–6 menu highlights (not full dump)
- `templates/feeds/noodle_feed.html`:
  - show "Why this shop fits persona"
  - show "Best order for persona" using taxonomy + protein/noodle preference

**Win condition**: templates render with no missing variables for 50 pages.

---

## G) Docs

Add:
- `docs/MENU_SYSTEM.md` (80/20 rule, archetypes, modifiers)
- update `docs/CONFIGS.md` to include taxonomy.yaml
- update `docs/QUALITY_GATES.md` with new lints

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
