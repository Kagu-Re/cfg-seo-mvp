# Patch TODO: Model Refactoring & Simplification

## A) Security: Prevent truth_traits leakage
- [ ] Add `Field(exclude=True)` to `truth_traits` in Shop model
- [ ] Verify truth_traits never appears in `.model_dump()` output
- [ ] Update any code that explicitly accesses truth_traits to use internal methods
- [ ] Add test to ensure truth_traits excluded from serialization

## B) Nutrition Simplification
- [ ] Remove `cost_thb` field from MenuItem model
- [ ] Remove `ingredients_netto_g` and `dish_brutto_g` from MenuItem (precise grams)
- [ ] Simplify `nutrition: Optional[NutritionInfo]` - make it optional/empty for MVP, or use coarse ranges
- [ ] Update `src/synth/nutrition_calculator.py` to remove cost calculations (keep nutrition calc for future if needed)
- [ ] Update menu generator to not calculate costs/precise weights
- [ ] Update templates to remove cost_thb and precise weight displays
- [ ] Keep `ingredient_weights` but simplify structure (see C) - remove weight_g if not needed, or keep simple list

## C) Structured Models: Ingredient Portions
- [ ] Create `IngredientPortion` model in `src/schema/models.py`:
  - `ingredient_id: str`
  - `label: str`
  - `role: str` (protein/noodle/broth/topping/herb)
  - `weight_g: float` (keep for now, can remove later if needed)
- [ ] Replace `List[Dict[str, Any]]` with `List[IngredientPortion]` in MenuItem
- [ ] Update `_breakdown_category_to_ingredients()` to return List[IngredientPortion]
- [ ] Update templates to use new structure
- [ ] Update all menu generation code

## D) Structured Models: Descriptions
- [ ] Create `DescriptionBlock` model:
  - `category: str`
  - `text: str`
  - `confidence: Optional[float] = None`
- [ ] Create `ShopDescriptions` model:
  - `front: List[DescriptionBlock] = Field(default_factory=list)`
  - `interior: List[DescriptionBlock] = Field(default_factory=list)`
  - `kitchen: List[DescriptionBlock] = Field(default_factory=list)`
  - `ingredients: List[DescriptionBlock] = Field(default_factory=list)`
- [ ] Change Shop.descriptions to `ShopDescriptions` type (no str fallback)
- [ ] Update description generation to always return structured format
- [ ] Remove template branching logic for str vs list
- [ ] Update templates to always iterate over List[DescriptionBlock]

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
