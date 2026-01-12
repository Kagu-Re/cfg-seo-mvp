# Prioritized Remaining Tasks (P1 & P2)

## Priority Ranking System

Tasks are ranked by:
1. **Dependency order** (tasks that block others)
2. **Impact** (how much value they add)
3. **Effort** (how much work they require)
4. **Risk reduction** (testing/validation tasks)

---

## P1 Tasks (High Priority - 16 remaining)

### **P1 - Tier 1: Critical Foundation (Do First)**

1. **C4.1: Create select_signature_dish() function** [P1]
   - **Why first**: Menu generation already returns signature, but needs explicit function
   - **Dependency**: None (menu generation complete)
   - **Impact**: High (signature dish is core feature)
   - **Effort**: Low (simple selection logic)
   - **Status**: Partially done (generate_shop_menu returns signature, needs extraction)

2. **C3.6: Test menu generation** [P1]
   - **Why second**: Critical validation of P0 work
   - **Dependency**: Menu generation complete
   - **Impact**: High (catches bugs early)
   - **Effort**: Medium (multiple test cases)
   - **Status**: Not started

3. **C4.2: Update generate_shop_menu() return** [P1]
   - **Why third**: Ensure signature dish is properly tracked
   - **Dependency**: C4.1
   - **Impact**: Medium (cleanup/refinement)
   - **Effort**: Low (small change)
   - **Status**: Partially done (already returns signature)

### **P1 - Tier 2: Template & Display (High User Impact)**

4. **F1.1: Update templates/cards/shop_card.html** [P1]
   - **Why**: Users need to see new menu features
   - **Dependency**: Menu generation (complete)
   - **Impact**: High (visible to users)
   - **Effort**: Medium (template work)
   - **Status**: Not started

5. **F1.3: Update templates/pages/shop_detail.html** [P1]
   - **Why**: Shop pages need to show menu highlights
   - **Dependency**: F1.1 (similar pattern)
   - **Impact**: High (visible to users)
   - **Effort**: Medium (template work)
   - **Status**: Not started

6. **F1.4: Test template rendering** [P1]
   - **Why**: Validate templates work
   - **Dependency**: F1.1, F1.3
   - **Impact**: Medium (catches rendering bugs)
   - **Effort**: Low (smoke tests)
   - **Status**: Not started

### **P1 - Tier 3: Quality & Uniqueness (Prevent Issues)**

7. **E1.1: Update quality dedupe to exclude menu text** [P1]
   - **Why**: Menus cause false duplicates
   - **Dependency**: Menu generation (complete)
   - **Impact**: Medium (prevents false positives)
   - **Effort**: Medium (needs dedupe logic update)
   - **Status**: Not started

8. **E2.2: Add shop-specific facts lint** [P1]
   - **Why**: Ensure uniqueness requirements
   - **Dependency**: Description generation (exists)
   - **Impact**: Medium (quality gate)
   - **Effort**: Medium (new lint rule)
   - **Status**: Not started

9. **E1.3: Test dedupe with menus** [P1]
   - **Why**: Validate dedupe fixes work
   - **Dependency**: E1.1
   - **Impact**: Medium (validation)
   - **Effort**: Low (test case)
   - **Status**: Not started

10. **E2.3: Integrate new lints into quality gates** [P1]
    - **Why**: Run all quality checks together
    - **Dependency**: E2.2
    - **Impact**: Medium (quality assurance)
    - **Effort**: Low (integration)
    - **Status**: Not started

11. **E2.4: Test quality gates** [P1]
    - **Why**: Validate quality system works
    - **Dependency**: E2.3
    - **Impact**: Medium (validation)
    - **Effort**: Low (test suite)
    - **Status**: Not started

### **P1 - Tier 4: Enhancements (Nice to Have)**

12. **D1.1: Update description generation to track facts** [P1]
    - **Why**: Shop-specific facts for uniqueness
    - **Dependency**: Description generation (exists)
    - **Impact**: Medium (improves uniqueness)
    - **Effort**: Medium (needs fact tracking)
    - **Status**: Not started

13. **D1.2: Add modifier-specific phrase injection** [P1]
    - **Why**: More shop-specific content
    - **Dependency**: D1.1
    - **Impact**: Medium (better descriptions)
    - **Effort**: Medium (phrase bank work)
    - **Status**: Not started

14. **D1.3: Implement fact derivation logic** [P1]
    - **Why**: Generate facts from traits/modifiers
    - **Dependency**: D1.1, D1.2
    - **Impact**: Medium (content quality)
    - **Effort**: Medium (logic implementation)
    - **Status**: Not started

15. **C3.5: Update dish name generation** [P1]
    - **Why**: Improve menu item names
    - **Dependency**: Menu generation (complete)
    - **Impact**: Low-Medium (cosmetic)
    - **Effort**: Low (name formatting)
    - **Status**: Not started

16. **B2.2: Add helper function for pattern matching** [P1]
    - **Why**: Code cleanup/refactoring
    - **Dependency**: B2.1 (complete)
    - **Impact**: Low (code quality)
    - **Effort**: Low (refactor)
    - **Status**: Not started (optional)

---

## P2 Tasks (Medium Priority - 13 remaining)

### **P2 - Tier 1: Testing (Validate Foundation)**

1. **C2.4: Test archetype selection** [P2]
   - **Why**: Validate P0 archetype selection works
   - **Dependency**: Archetype selection (complete)
   - **Impact**: High (catches selection bugs)
   - **Effort**: Medium (test cases)
   - **Status**: Not started

2. **C1.4: Update tests** [P2]
   - **Why**: Test MenuItem with new fields
   - **Dependency**: MenuItem model (complete)
   - **Impact**: Medium (validation)
   - **Effort**: Low (test updates)
   - **Status**: Not started

3. **C4.3: Validate signature dish** [P2]
   - **Why**: Ensure signature dish logic is correct
   - **Dependency**: C4.1, C4.2
   - **Impact**: Medium (validation)
   - **Effort**: Low (validation logic)
   - **Status**: Not started

4. **C4.4: Test signature dish selection** [P2]
   - **Why**: Test signature dish selection
   - **Dependency**: C4.3
   - **Impact**: Medium (test coverage)
   - **Effort**: Low (test cases)
   - **Status**: Not started

5. **B2.3: Test determinism** [P2]
   - **Why**: Ensure deterministic pattern matching
   - **Dependency**: B2.1 (complete)
   - **Impact**: Medium (determinism validation)
   - **Effort**: Low (test cases)
   - **Status**: Not started

6. **B1.4: Update tests** [P2]
   - **Why**: Test ShopModifiers with signature_modifiers
   - **Dependency**: B1.1 (complete)
   - **Impact**: Low-Medium (test coverage)
   - **Effort**: Low (test updates)
   - **Status**: Not started

### **P2 - Tier 2: Documentation (Knowledge Transfer)**

7. **G1.1: Create docs/MENU_SYSTEM.md** [P2]
   - **Why**: Document the 80/20 archetype system
   - **Dependency**: Menu system (complete)
   - **Impact**: High (future maintenance)
   - **Effort**: Medium (writing docs)
   - **Status**: Not started

8. **G1.2: Update docs/CONFIGS.md** [P2]
   - **Why**: Document taxonomy.yaml structure
   - **Dependency**: Taxonomy config (complete)
   - **Impact**: High (configuration reference)
   - **Effort**: Low (update existing doc)
   - **Status**: Not started

9. **G1.3: Update docs/QUALITY_GATES.md** [P2]
   - **Why**: Document new quality checks
   - **Dependency**: Quality gates (P1 tasks)
   - **Impact**: Medium (documentation)
   - **Effort**: Low (update existing doc)
   - **Status**: Not started

### **P2 - Tier 3: Enhancements & Validation**

10. **D1.4: Add validation in quality gates** [P2]
    - **Why**: Validate shop-specific facts
    - **Dependency**: D1.1-D1.3 (P1)
    - **Impact**: Medium (quality assurance)
    - **Effort**: Medium (gate integration)
    - **Status**: Not started

11. **D1.5: Test fact generation** [P2]
    - **Why**: Test fact derivation logic
    - **Dependency**: D1.3
    - **Impact**: Medium (validation)
    - **Effort**: Low (test cases)
    - **Status**: Not started

12. **E2.1: Add menu similarity lint** [P2]
    - **Why**: Prevent menu duplication
    - **Dependency**: Menu generation (complete)
    - **Impact**: Low-Medium (quality check)
    - **Effort**: Medium (similarity logic)
    - **Status**: Not started

13. **F1.2: Update templates/feeds/noodle_feed.html** [P2]
    - **Why**: Show menu info in feed pages
    - **Dependency**: F1.1 (P1)
    - **Impact**: Low (enhancement)
    - **Effort**: Low (template update)
    - **Status**: Not started

---

## Recommended Execution Order

### **Phase 1: Core Functionality (Week 1)**
1. C4.1, C4.2 (signature dish) - 1-2 hours
2. C3.6 (menu generation tests) - 2-3 hours
3. F1.1, F1.3 (templates) - 2-3 hours
4. F1.4 (template tests) - 1 hour

### **Phase 2: Quality & Validation (Week 1-2)**
5. E1.1, E1.3 (dedupe fixes) - 2-3 hours
6. E2.2, E2.3, E2.4 (quality gates) - 3-4 hours
7. C2.4, C1.4, C4.3, C4.4 (testing) - 2-3 hours

### **Phase 3: Enhancements (Week 2)**
8. D1.1-D1.3 (description facts) - 3-4 hours
9. D1.4, D1.5 (fact validation) - 2 hours
10. C3.5, B2.2 (minor enhancements) - 1-2 hours

### **Phase 4: Documentation (Week 2-3)**
11. G1.1-G1.3 (documentation) - 2-3 hours
12. E2.1, F1.2 (remaining enhancements) - 2 hours
13. B2.3, B1.4 (remaining tests) - 1-2 hours

**Total Estimated Time**: ~25-35 hours

---

## Quick Wins (Low Effort, High Impact)

1. **C4.1, C4.2** - Signature dish function (1-2 hours)
2. **F1.1, F1.3** - Templates (2-3 hours, visible impact)
3. **G1.1, G1.2** - Documentation (2 hours, high value)
4. **C2.4, C1.4** - Tests (2 hours, validation)
