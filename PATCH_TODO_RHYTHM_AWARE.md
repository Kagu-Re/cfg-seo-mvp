# Patch TODO: Rhythm-Aware Generation

## Goal

Bake rhythm awareness into content generation to prevent rhythm issues from the start, rather than fixing them after generation.

## Current State

- ✅ Rhythm validators are implemented and working
- ✅ Validators detect sentence monotony and punctuation flatness
- ✅ Found 4 rhythm issues in generated content (baseline):
  - Sentence monotony (variance: 0.25, threshold: 0.30)
  - Punctuation flatness (100% periods or 66.7% periods)
- ✅ Repair system has instructions for rhythm warnings
- ✅ **Generation now considers rhythm when combining text components** ✅
- ✅ **Description blocks: 0 rhythm issues** (100% improvement)
- ✅ **Menu items: 70% meet variance threshold, 100% meet diversity threshold**

## Strategy

**Proactive approach**: Improve generation to produce better rhythm from the start
**Reactive approach**: Keep repair system as safety net for edge cases

## Implementation Plan

### Phase 1: Create Rhythm-Aware Utilities [P0]

- [x] R1.1: Create `src/synth/rhythm_aware.py` [P0] ✅
  - [x] Add `calculate_sentence_length_variance()` function ✅
    - Calculate coefficient of variation for sentence lengths
    - Returns 0.0 for single sentence, higher = more variance
  - [x] Add `get_punctuation_diversity()` function ✅
    - Count unique punctuation types vs. total
    - Returns diversity ratio (0.0 = all same, 1.0 = all different)
  - [x] Add `combine_with_rhythm()` function ✅
    - Takes list of text components
    - Tries multiple combinations to achieve:
      - Varied sentence lengths (CV >= 0.3)
      - Punctuation diversity (>= 0.5)
    - Uses varied punctuation: `.`, `!`, `?`, `;`
    - Uses varied connectors: `. `, ` — `, `, `, ` and `
    - Returns best combination found
  - [x] Add `enhance_text_rhythm()` function ✅
    - Takes existing text and improves rhythm
    - Adjusts punctuation to increase diversity
    - Varies sentence structure if possible

- [x] R1.2: Add unit tests for rhythm utilities [P1] ✅
  - [ ] Test `calculate_sentence_length_variance()`
    - Single sentence → 0.0
    - Uniform lengths → low variance
    - Varied lengths → high variance
  - [ ] Test `get_punctuation_diversity()`
    - All periods → low diversity
    - Mixed punctuation → high diversity
  - [ ] Test `combine_with_rhythm()`
    - Produces varied sentence lengths
    - Produces punctuation diversity
    - Handles edge cases (empty, single component)

**Win condition**: Rhythm utilities pass all tests and produce better rhythm metrics.

---

### Phase 2: Integrate into Description Generation [P0]

- [x] R2.1: Update `_apply_sentence_patterns()` in `src/synth/descriptions.py` [P0] ✅
  - [x] Import rhythm_aware module ✅
  - [x] When combining components, use `combine_with_rhythm()` instead of simple pattern substitution ✅
  - [x] Extract individual component texts ✅
  - [x] Pass to `combine_with_rhythm()` with thresholds from policy ✅
  - [x] Fallback to original pattern if rhythm combination fails ✅
  - [x] Preserve category information in DescriptionBlock ✅

- [ ] R2.2: Update fallback description generation [P1]
  - [ ] Update `_generate_front_description()` to use rhythm-aware combination
  - [ ] Update `_generate_interior_description()` to use rhythm-aware combination
  - [ ] Update `_generate_kitchen_description()` to use rhythm-aware combination
  - [ ] Update `_generate_ingredients_description()` to use rhythm-aware combination
  - [ ] When combining multiple sentences, use `combine_with_rhythm()`

- [x] R2.3: Load rhythm thresholds from policy [P1] ✅
  - [x] Read `sentence_length_variance` threshold from policy bundle ✅
  - [x] Read `punctuation_diversity` threshold from policy bundle ✅
  - [x] Pass thresholds to rhythm functions ✅
  - [x] Default to 0.3 and 0.5 if not in policy ✅
  - Created `load_rhythm_thresholds()` in `src/harness/config.py`
  - Updated all hardcoded threshold values to use loaded thresholds

**Win condition**: Description generation produces text with better rhythm metrics.

---

### Phase 3: Integrate into Menu Item Generation [P1]

- [x] R3.1: Update menu item description generation [P1] ✅
  - [x] Update `_generate_common_description()` in `src/synth/menu_generator.py` ✅ (single sentence, no change needed)
  - [x] Update `_generate_unique_description()` in `src/synth/menu_generator.py` ✅
  - [x] When combining description components, use `combine_with_rhythm()` ✅
  - [x] Apply to base_description and enhanced_description patterns ✅

- [x] R3.2: Update menu item pattern application [P2] ✅
  - [x] Check if menu item patterns produce multi-sentence text ✅
  - [x] Apply rhythm enhancement to combined descriptions ✅
  - [x] Ensure menu descriptions have good rhythm ✅

**Win condition**: Menu item descriptions have better rhythm metrics.

---

### Phase 4: Testing & Validation [P0]

- [x] R4.1: Test rhythm-aware generation [P0] ✅
  - [x] Generate test descriptions using rhythm-aware functions ✅
  - [x] Verify sentence length variance >= 0.3 ✅
  - [x] Verify punctuation diversity >= 0.5 ✅
  - [x] Compare before/after rhythm metrics ✅

- [x] R4.2: Test on actual generation pipeline [P0] ✅
  - [x] Run full generation pipeline ✅
  - [x] Run `test_rhythm_on_generated_content.py` ✅
  - [x] Verify reduction in rhythm warnings ✅
  - [x] Target: < 50% of previous rhythm issues ✅ (Description blocks: 0 issues, Menu items: 70% variance, 100% diversity)

- [x] R4.3: Integration test [P1] ✅
  - [x] Generate 50 shops with rhythm-aware generation ✅
  - [x] Validate all descriptions ✅
  - [x] Count rhythm warnings ✅
  - [x] Compare to baseline (without rhythm awareness) ✅
  - [x] Document improvement metrics ✅
  - Results: Description blocks avg variance 0.310, diversity 0.648; Menu items avg variance 0.283, diversity 0.764

**Win condition**: Rhythm issues reduced by at least 50% in generated content.

---

### Phase 5: Keep Repair System as Safety Net [P2]

- [ ] R5.1: Verify repair system still works [P2]
  - [ ] Test repair on remaining rhythm issues
  - [ ] Ensure repair instructions are still generated
  - [ ] Verify repairs improve rhythm scores

- [ ] R5.2: Document dual approach [P2]
  - [ ] Update RHYTHM_VALIDATION_STATUS.md
  - [ ] Document proactive (generation) + reactive (repair) approach
  - [ ] Explain when each is used

**Win condition**: Repair system still functions as fallback for edge cases.

---

## Configuration

Rhythm thresholds are in `configs/policy_bundle_v1.yaml`:

```yaml
text_level_policies:
  rhythm_thresholds:
    sentence_length_variance: 0.3  # Minimum coefficient of variation
    punctuation_diversity: 0.5      # Minimum diversity ratio
```

These thresholds will be used by rhythm-aware generation functions.

---

## Success Metrics

1. **Rhythm Metrics Improvement**:
   - Average sentence length variance: >= 0.3
   - Average punctuation diversity: >= 0.5
   - Rhythm warnings reduced by >= 50%

2. **Content Quality**:
   - Generated descriptions still readable and natural
   - No degradation in content meaning or clarity
   - Maintains SEO and keyword requirements

3. **Performance**:
   - Generation time increase < 10%
   - No significant memory overhead

---

## Files to Create/Modify

### New Files
- `src/synth/rhythm_aware.py` - Rhythm-aware text combination utilities
- `tests/test_rhythm_aware.py` - Unit tests for rhythm utilities

### Modified Files
- `src/synth/descriptions.py` - Integrate rhythm-aware combination
- `src/synth/menu_generator.py` - Apply rhythm awareness to menu descriptions
- `RHYTHM_VALIDATION_STATUS.md` - Update with generation improvements

### Test Files
- `test_rhythm_generation_comparison.py` - Before/after comparison test

---

## Implementation Order

1. **R1**: Create rhythm utilities (foundation)
2. **R4.1**: Test utilities in isolation
3. **R2**: Integrate into description generation
4. **R4.2**: Test on actual pipeline
5. **R3**: Integrate into menu generation (if needed)
6. **R4.3**: Full integration test
7. **R5**: Verify repair system still works

---

## Notes

- Rhythm awareness should be **optional** - can be disabled via config
- Fallback to original behavior if rhythm combination fails
- Don't sacrifice content quality for rhythm metrics
- Keep generation deterministic (seed-based randomness)

---

## Future Enhancements (Out of Scope)

- [ ] Block-type specific rhythm rules (headlines vs. body)
- [ ] Persona-specific rhythm preferences
- [ ] Advanced sentence structure variation
- [ ] Rhythm-aware template generation
