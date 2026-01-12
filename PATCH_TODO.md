# Patch TODO: Model Refactoring & Simplification

## A) Security: Prevent truth_traits leakage
- [x] Add `Field(exclude=True)` to `truth_traits` in Shop model
- [x] Verify truth_traits never appears in `.model_dump()` output
- [x] Update any code that explicitly accesses truth_traits to use internal methods
- [x] Add test to ensure truth_traits excluded from serialization

## B) Nutrition Simplification
- [x] Remove `cost_thb` field from MenuItem model
- [x] Remove `ingredients_netto_g` and `dish_brutto_g` from MenuItem (precise grams)
- [x] Simplify `nutrition: Optional[NutritionInfo]` - make it optional/empty for MVP, or use coarse ranges
- [x] Update `src/synth/nutrition_calculator.py` to remove cost calculations (keep nutrition calc for future if needed)
- [x] Update menu generator to not calculate costs/precise weights
- [x] Update templates to remove cost_thb and precise weight displays
- [x] Keep `ingredient_weights` but simplify structure (see C) - remove weight_g if not needed, or keep simple list

## C) Structured Models: Ingredient Portions
- [x] Create `IngredientPortion` model in `src/schema/models.py`:
  - `ingredient_id: str`
  - `label: str`
  - `role: str` (protein/noodle/broth/topping/herb)
  - `weight_g: float` (keep for now, can remove later if needed)
- [x] Replace `List[Dict[str, Any]]` with `List[IngredientPortion]` in MenuItem
- [x] Update `_breakdown_category_to_ingredients()` to return List[IngredientPortion]
- [x] Update templates to use new structure
- [x] Update all menu generation code

## D) Structured Models: Descriptions
- [x] Create `DescriptionBlock` model:
  - `category: str`
  - `text: str`
  - `confidence: Optional[float] = None`
- [x] Create `ShopDescriptions` model:
  - `front: List[DescriptionBlock] = Field(default_factory=list)`
  - `interior: List[DescriptionBlock] = Field(default_factory=list)`
  - `kitchen: List[DescriptionBlock] = Field(default_factory=list)`
  - `ingredients: List[DescriptionBlock] = Field(default_factory=list)`
- [x] Change Shop.descriptions to `ShopDescriptions` type (no str fallback)
- [x] Update description generation to always return structured format
- [x] Remove template branching logic for str vs list
- [x] Update templates to always iterate over List[DescriptionBlock]

## E) Menu Archetypes System (Future Enhancement - Note for v2)
- [ ] Add `menu_archetypes` section to taxonomy.yaml
- [ ] Create archetype selection logic based on shop traits/modifiers
- [ ] Add `origin_id` field to MenuItem (points to archetype item ID)
- [ ] Add `variation_kind` field to MenuItem (noodle_swap, protein_swap, etc.)
- [ ] Update menu generation to use archetypes
- [ ] Implement modifier-based uniqueness (swapping axes, adding signature toppings)

## F) Quality Gates (Future Enhancement - Note for v2)
- [ ] Menu similarity gate (cross-shop menu text similarity < 0.85)
- [ ] Description uniqueness gate (min 3 shop-specific facts, 1 signature mention)

## G) Taxonomy Additions (Future Enhancement - Note for v2)
- [ ] Add toppings/herbs/condiments taxonomy
- [ ] Add granular noodle forms (base/cut/texture)
- [ ] Add dietary tags (vegan/vegetarian/pescatarian/pork-free)

## Implementation Order
1. A (Security - prevent truth leakage) - CRITICAL
2. D (Structured descriptions) - Clean up type safety
3. C (Ingredient portions model) - Clean up type safety
4. B (Nutrition simplification) - Remove complexity

E, F, G are marked for v2 and can be tracked separately.
