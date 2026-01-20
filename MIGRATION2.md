# Migration Guide v2: Semantic Vocabulary + Policy-Guided Copy Harness

**Purpose**: Document migration path from current CFG/SEO Factory MVP to Semantic Vocabulary + Policy-Guided Copy Harness system.

**Status**: Planning Phase  
**Target Branch**: `feature/semantic-harness`  
**Created**: 2026-01-15

---

## Table of Contents

1. [Migration Overview](#migration-overview)
2. [Architecture Mapping](#architecture-mapping)
3. [Phase 1: Foundation (Rank-Only Harness)](#phase-1-foundation-rank-only-harness)
4. [Phase 2: Semantic Layer Enhancement](#phase-2-semantic-layer-enhancement)
5. [Phase 3: Warning System](#phase-3-warning-system)
6. [Phase 4: Repair Loop](#phase-4-repair-loop)
7. [Backward Compatibility](#backward-compatibility)
8. [Migration Checklist](#migration-checklist)
9. [Testing Strategy](#testing-strategy)
10. [Rollback Plan](#rollback-plan)

---

## Migration Overview

### Goal

Evolve the current config-driven SEO factory into a semantic vocabulary system with policy-guided content generation harness, while maintaining backward compatibility and incremental rollout.

### Current System (Baseline)

- **Config-driven**: YAML configs (personas, keywords, traits, campaigns)
- **Template-based**: Jinja templates with structured rendering
- **Quality gates**: Pass/fail validation (keywords, dedupe, claims policy)
- **Campaign system**: A/B testing with variations and winner selection
- **Admin dashboard**: Campaign management and traffic simulation

### Target System

- **Semantic layer**: Concept registry with stable IDs, relations graph, persona profiles
- **Policy layer**: Versioned PolicyBundle controlling generation
- **Lexicon layer**: Multi-label store per concept (tone/channel/locale variants)
- **Harness wrapper**: Scoring, warnings, ranking, optional repair loop
- **Warning system**: Threshold-based feedback (not just pass/fail)

### Migration Strategy

**Incremental Evolution** (NOT rewrite):
1. Add new modules alongside existing code
2. Use feature flags for gradual rollout
3. Maintain backward compatibility throughout
4. Migrate components incrementally
5. Keep existing functionality working

---

## Architecture Mapping

### Concept Mapping: Current → Target

| Target System Component | Current System | Evolution Path |
|------------------------|---------------|----------------|
| **Concept Registry** | `personas.yaml` + `keyword_map.yaml` + `traits.yaml` | Add `concept_id` fields, create `concept_registry.yaml` |
| **Relations Graph** | Persona weights, campaign selection rules | Extract to `relations.yaml`, formalize relation types |
| **Persona Profile** | `personas.yaml` (already persona-weighted) | Enhance with concept mapping, add policy weights |
| **Lexicon Bundle** | `keyword_map.yaml` + persona `language_style` | Expand to multi-label store per concept |
| **Template Library** | `templates/` (Jinja) | Add pattern tags (rhythm primitives) |
| **PolicyBundle** | `campaigns.yaml` + `claims_policy.yaml` | Version configs, formalize as PolicyBundle |
| **Harness** | Wrap `generate_campaigns.py` / `generate_pages.py` | Create `src/harness/` module |
| **Quality Gates** | `src/quality/run_all.py` | Extend to warning system with scores |

### Four-Layer Architecture

```
┌─────────────────────────────────────────────────────────┐
│ Semantic Layer                                          │
│ - Concept Registry (concept_id, type, definition)      │
│ - Relations Graph (broader/narrower, requires, etc.)   │
│ - Persona Profiles (concept-weighted trait sets)        │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ Logic Layer                                             │
│ - Constraints (banned concepts, required concepts)      │
│ - Selection Rules (persona matching, campaign filters)  │
│ - Compatibility Checks (cannot_coexist, requires)       │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ Structure Layer                                         │
│ - Templates (Jinja - existing)                          │
│ - Pattern Tags (cadence_ladder, parallelism, etc.)      │
│ - Block Structure (headline, body, CTA)                 │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ Rendering Layer                                         │
│ - Label Selection (from Lexicon Bundle)                 │
│ - Text Assembly (template + labels)                     │
│ - Final Output (HTML/MD)                                │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ Harness (Wrapper)                                       │
│ - Validation (concept, rendering, rhythm, persuasion)   │
│ - Scoring (0-1 per dimension)                           │
│ - Warnings (threshold signals)                          │
│ - Ranking (N candidates → best)                         │
│ - Repair Loop (optional, Phase 4)                       │
└─────────────────────────────────────────────────────────┘
```

---

## Phase 1: Foundation (Rank-Only Harness)

**Status**: Not Started  
**Priority**: P0 (Critical)  
**Estimated Time**: 2-3 days

### Goals

- Create harness module structure
- Implement rank-only wrapper (MVP)
- Wrap existing campaign generation
- Add basic scoring (text-level)
- Maintain 100% backward compatibility

### Tasks

#### P1.1: Create Harness Module Structure [P0]

- [ ] Create `src/harness/` directory
- [ ] Create `src/harness/__init__.py`
- [ ] Create `src/harness/core.py` (harness wrapper class)
- [ ] Create `src/harness/scoring.py` (scoring functions)
- [ ] Create `src/harness/validators.py` (validation functions)
- [ ] Create `src/harness/types.py` (harness data models)

**Files to create:**
```
src/harness/
├── __init__.py
├── core.py              # Harness wrapper class
├── scoring.py           # Scoring functions
├── validators.py        # Validators (text-level initially)
├── types.py             # Data models (PageSpec, DraftBlock, Warning)
└── config.py            # Harness configuration loading
```

**MIGRATION**: No breaking changes - new module only

---

#### P1.2: Implement PageSpec Model [P0]

- [ ] Create `PageSpec` dataclass in `src/harness/types.py`:
  ```python
  @dataclass
  class PageSpec:
      vertical: str
      service: str
      offer: str
      persona: Persona
      intent: str
      channel: str  # "landing", "ad", "email"
      locale: str
      constraints: Dict[str, List[str]]  # claims_allowed, claims_banned
      time_window: Optional[str] = None
  ```
- [ ] Create `DraftBlock` dataclass:
  ```python
  @dataclass
  class DraftBlock:
      block_id: str
      block_type: str  # "headline", "body", "cta"
      text: str
      pattern_tags: List[str] = field(default_factory=list)
      concept_trace: List[str] = field(default_factory=list)  # Optional initially
      keyword_tags: List[str] = field(default_factory=list)
      facts_used: List[str] = field(default_factory=list)
  ```
- [ ] Create `Warning` dataclass:
  ```python
  @dataclass
  class Warning:
      code: str
      severity: str  # "info", "warn", "error"
      score: float  # 0-1
      span: Tuple[str, Optional[int], Optional[int]]  # block_id, start_sentence, end_sentence
      suggested_actions: List[str] = field(default_factory=list)
  ```

**MIGRATION**: New types only, no existing code changes

---

#### P1.3: Implement Text-Level Validators [P0]

- [ ] Create keyword dominance validator in `src/harness/validators.py`:
  - Check if any keyword appears > threshold (default 2%)
  - Return warning if exceeded
- [ ] Create rhythm validator:
  - Check sentence length monotony
  - Check punctuation diversity
- [ ] Create duplication validator:
  - Check repeat distance (phrases too close)
  - Check duplicate density
- [ ] Create persuasion balance validator:
  - Count urgency markers
  - Check proof presence
  - Check mode distribution (rational vs emotional)

**Files to modify:**
- Create `src/harness/validators.py`

**MIGRATION**: New validators, no changes to existing quality gates (can coexist)

---

#### P1.4: Implement Basic Scoring [P0]

- [ ] Create scoring functions in `src/harness/scoring.py`:
  - `score_keyword_dominance(block: DraftBlock) -> float`
  - `score_rhythm(block: DraftBlock) -> float`
  - `score_persuasion_balance(blocks: List[DraftBlock]) -> float`
  - `score_overall(draft: List[DraftBlock], warnings: List[Warning]) -> float`
- [ ] Return scores 0-1 (higher = better)
- [ ] Aggregate warnings into overall score

**Files to create:**
- `src/harness/scoring.py`

**MIGRATION**: New scoring module, no changes to existing code

---

#### P1.5: Create Rank-Only Harness Wrapper [P0]

- [ ] Create `Harness` class in `src/harness/core.py`:
  ```python
  class Harness:
      def __init__(self, policy_bundle: Dict, lexicon_bundle: Dict):
          self.policy = policy_bundle
          self.lexicon = lexicon_bundle
          self.validators = load_validators()
      
      def generate_and_rank(
          self,
          page_spec: PageSpec,
          generator_fn: Callable,
          n_candidates: int = 3
      ) -> Tuple[List[DraftBlock], List[Warning], float]:
          """Generate N candidates, validate, rank, return best."""
          candidates = []
          for i in range(n_candidates):
              draft = generator_fn(page_spec)
              warnings = self.validate(draft)
              score = self.score(draft, warnings)
              candidates.append((draft, warnings, score))
          
          # Rank by score
          candidates.sort(key=lambda x: x[2], reverse=True)
          best_draft, best_warnings, best_score = candidates[0]
          
          return best_draft, best_warnings, best_score
  ```

**Files to create:**
- `src/harness/core.py`

**MIGRATION**: New wrapper class, existing generators unchanged (called as `generator_fn`)

---

#### P1.6: Integrate Harness with Campaign Generation [P0]

- [ ] Add harness wrapper to `src/pipeline/generate_campaigns.py`:
  - Option 1: Feature flag `USE_HARNESS=false` (default)
  - Option 2: New CLI flag `--use-harness`
- [ ] Load PolicyBundle from config (initially use `campaigns.yaml` + `claims_policy.yaml`)
- [ ] Load LexiconBundle from config (initially use `keyword_map.yaml` + personas)
- [ ] Wrap existing variation generation:
  ```python
  if use_harness:
      harness = Harness(policy_bundle, lexicon_bundle)
      best_variation, warnings, score = harness.generate_and_rank(
          page_spec=page_spec,
          generator_fn=lambda spec: generate_variation(spec),
          n_candidates=3
      )
  else:
      # Existing generation (no changes)
      best_variation = generate_variation(page_spec)
  ```
- [ ] Log warnings to audit log

**Files to modify:**
- `src/pipeline/generate_campaigns.py` (add harness integration, feature flag)

**MIGRATION**: 
- Feature flag ensures backward compatibility
- Default: harness disabled (existing behavior)
- Optional: enable harness via flag

---

#### P1.7: Create PolicyBundle v1 Loader [P0]

- [ ] Create `src/harness/config.py`:
  - Load PolicyBundle from `configs/policy_bundle_v1.yaml` (new file)
  - Load LexiconBundle from `configs/lexicon_bundle_v1.yaml` (new file)
  - Fallback to existing configs if new files don't exist
- [ ] Create minimal `configs/policy_bundle_v1.yaml`:
  ```yaml
  version: "1.0"
  text_level_policies:
    keyword_dominance_threshold: 0.02  # 2%
    phrase_reuse_distance: 3  # sentences
    rhythm_thresholds:
      sentence_length_variance: 0.3
      punctuation_diversity: 0.5
  persuasion_distribution:
    urgency_max_ratio: 0.3
    proof_required: true
  ```
- [ ] Create minimal `configs/lexicon_bundle_v1.yaml`:
  ```yaml
  version: "1.0"
  # Initially empty, will map existing keywords
  concepts: {}
  ```

**Files to create:**
- `src/harness/config.py`
- `configs/policy_bundle_v1.yaml`
- `configs/lexicon_bundle_v1.yaml`

**MIGRATION**: New configs only, fallback to existing configs ensures compatibility

---

#### P1.8: Add Harness Tests [P0]

- [ ] Create `tests/test_harness.py`:
  - Test harness initialization
  - Test validator functions
  - Test scoring functions
  - Test rank-only flow (generate → validate → rank)
- [ ] Test backward compatibility (harness disabled = existing behavior)
- [ ] Test feature flag (enable/disable harness)

**Files to create:**
- `tests/test_harness.py`

**MIGRATION**: New tests only

---

### Phase 1 Win Condition

✅ Harness wrapper works in rank-only mode  
✅ Can generate 3 candidates, validate, rank, return best  
✅ Feature flag allows disabling (backward compatibility)  
✅ All existing tests still pass  
✅ No breaking changes to existing code

---

## Phase 2: Semantic Layer Enhancement

**Status**: Not Started  
**Priority**: P1 (High)  
**Estimated Time**: 4-5 days

### Goals

- Create Concept Registry with stable IDs
- Map existing personas/keywords/traits to concepts
- Create Relations Graph
- Enhance Lexicon Bundle with concept labels
- Add concept trace to generation (optional initially)

### Tasks

#### P2.1: Create Concept Registry [P1]

- [ ] Create `configs/concept_registry.yaml`:
  ```yaml
  version: "1.0"
  concepts:
    - concept_id: "persona.nomad_focus"
      type: "persona"
      definition: "Persona prioritizing quiet, fast, predictable choices"
      scope_note: "Not focused on authenticity or adventure"
      examples: ["quiet noodle shop", "work-friendly"]
      exclusions: ["loud", "touristy"]
    
    - concept_id: "intent.quiet_lunch"
      type: "intent"
      definition: "Seeking quiet environment for lunch"
      scope_note: "Different from 'quick lunch' (speed focus)"
      examples: ["quiet lunch spot", "peaceful meal"]
    
    - concept_id: "constraint.low_risk"
      type: "constraint"
      definition: "Preferring predictable, low-risk choices"
      scope_note: "Not necessarily cheap, but reliable"
      
    - concept_id: "offer.free_audit"
      type: "offer"
      definition: "Free consultation or assessment"
      scope_note: "Not a discount, but free service"
      
    - concept_id: "proof.case_study"
      type: "proof"
      definition: "Example success story"
      scope_note: "Not a testimonial (single quote)"
  ```
- [ ] Create loader in `src/harness/concept_registry.py`:
  - Load concept registry
  - Provide lookup by concept_id
  - Provide search by type

**Files to create:**
- `configs/concept_registry.yaml`
- `src/harness/concept_registry.py`

**MIGRATION**: New config and loader, existing code unchanged

---

#### P2.2: Map Existing Configs to Concepts [P1]

- [ ] Create migration script `scripts/map_concepts.py`:
  - Map persona IDs to `persona.*` concepts
  - Map keywords to `intent.*` concepts
  - Map traits to `constraint.*` or `trait.*` concepts
- [ ] Create mapping file `configs/concept_mapping.yaml`:
  ```yaml
  persona_mapping:
    nomad_focus: "persona.nomad_focus"
    athlete_recovery: "persona.athlete_recovery"
  
  keyword_mapping:
    "quiet lunch noodle shop": "intent.quiet_lunch"
    "post-gym noodles": "intent.recovery_meal"
  
  trait_mapping:
    Quiet: "trait.quiet"
    "Fast service": "trait.fast_service"
  ```
- [ ] Update harness to use concept IDs when available

**Files to create:**
- `scripts/map_concepts.py`
- `configs/concept_mapping.yaml`

**MIGRATION**: Mapping layer, existing configs still work (dual support)

---

#### P2.3: Create Relations Graph [P1]

- [ ] Create `configs/relations.yaml`:
  ```yaml
  version: "1.0"
  relations:
    - source: "persona.nomad_focus"
      relation_type: "requires"
      target: "trait.quiet"
      weight: 1.5
    
    - source: "intent.quiet_lunch"
      relation_type: "broader"
      target: "intent.lunch"
    
    - source: "constraint.low_risk"
      relation_type: "cannot_coexist"
      target: "trait.adventurous"
    
    - source: "intent.recovery_meal"
      relation_type: "requires"
      target: "trait.high_protein"
  ```
- [ ] Create loader in `src/harness/relations.py`:
  - Load relations
  - Query relations (get related concepts, check constraints)

**Files to create:**
- `configs/relations.yaml`
- `src/harness/relations.py`

**MIGRATION**: New config and loader, existing logic unchanged

---

#### P2.4: Enhance Lexicon Bundle [P1]

- [ ] Update `configs/lexicon_bundle_v1.yaml`:
  ```yaml
  version: "1.0"
  concepts:
    "persona.nomad_focus":
      preferred_label: "Nomad Focus Mode"
      alternates: ["work mode", "focus mode"]
      variants:
        landing:
          en: "Quiet Workspace-Friendly"
          th: "เหมาะสำหรับทำงาน"
        ad:
          en: "Work-Friendly"
        email:
          en: "Quiet & Focused"
      
    "intent.quiet_lunch":
      preferred_label: "quiet lunch"
      alternates: ["peaceful meal", "calm dining"]
      variants:
        calm:
          en: "peaceful lunch"
        punchy:
          en: "quiet spot"
  ```
- [ ] Create loader in `src/harness/lexicon.py`:
  - Load lexicon
  - Get label for concept_id (by context: channel/tone/locale)
  - Get alternates

**Files to modify:**
- `configs/lexicon_bundle_v1.yaml` (expand structure)

**MIGRATION**: Expand existing file, maintain backward compatibility (preferred_label fallback)

---

#### P2.5: Add Concept Trace (Optional) [P1]

- [ ] Update generators to optionally return concept_trace:
  - Modify `generate_campaigns.py` to populate `concept_trace` in DraftBlock
  - Map keywords → concepts using mapping
  - Add concept IDs to DraftBlock.concept_trace
- [ ] Make concept_trace optional (empty list if not provided)

**Files to modify:**
- `src/pipeline/generate_campaigns.py` (optional concept trace)

**MIGRATION**: Optional field, defaults to empty list (backward compatible)

---

#### P2.6: Implement Concept-Level Validators [P1]

- [ ] Create concept validators in `src/harness/validators.py`:
  - `validate_concept_dominance()` - check if one concept overused
  - `validate_required_concepts()` - check required concepts present
  - `validate_forbidden_concepts()` - check banned concepts absent
  - `validate_conflicting_concepts()` - check cannot_coexist violations
  - `validate_concept_drift()` - check concepts stay in cluster
- [ ] Only run if concept_trace present (graceful degradation)

**Files to modify:**
- `src/harness/validators.py` (add concept validators)

**MIGRATION**: New validators, run only if concept_trace available

---

### Phase 2 Win Condition

✅ Concept Registry created with ~50-100 initial concepts  
✅ Existing personas/keywords mapped to concepts  
✅ Relations Graph functional  
✅ Lexicon Bundle supports multi-label variants  
✅ Concept trace optional but works when provided  
✅ Backward compatibility maintained (works without concepts)

---

## Phase 3: Warning System

**Status**: Not Started  
**Priority**: P1 (High)  
**Estimated Time**: 3-4 days

### Goals

- Enhance validators to emit warnings (not just pass/fail)
- Implement warning threshold system
- Add warning aggregation and reporting
- Integrate warnings into admin dashboard

### Tasks

#### P3.1: Implement Warning Threshold System [P1]

- [ ] Update validators to return warnings with scores:
  - Change from `bool` return to `List[Warning]`
  - Score severity (0.0 = perfect, 1.0 = failure)
  - Set thresholds (warn at 0.7, error at 0.9)
- [ ] Create warning code constants:
  ```python
  # src/harness/warning_codes.py
  SEMANTIC_CONCEPT_DOMINANCE = "semantic.concept_dominance"
  SEMANTIC_MISSING_REQUIRED = "semantic.missing_required"
  RENDERING_KEYWORD_DOMINANCE = "rendering.keyword_dominance"
  RENDERING_REPEAT_DISTANCE = "rendering.repeat_distance"
  RHYTHM_SENTENCE_MONOTONY = "rhythm.sentence_monotony"
  PERSUASION_URGENCY_OVERUSE = "persuasion.urgency_overuse"
  # ... etc
  ```

**Files to create:**
- `src/harness/warning_codes.py`

**Files to modify:**
- `src/harness/validators.py` (return warnings instead of bool)

**MIGRATION**: Validators return warnings (list), can check `len(warnings) == 0` for pass/fail

---

#### P3.2: Implement Warning Aggregation [P1]

- [ ] Create warning aggregator in `src/harness/core.py`:
  - Group warnings by family (semantic, rendering, rhythm, persuasion)
  - Calculate per-family scores
  - Calculate overall warning score
  - Generate warning report
- [ ] Create warning report format:
  ```python
  @dataclass
  class WarningReport:
      total_warnings: int
      warnings_by_family: Dict[str, int]
      warnings_by_severity: Dict[str, int]
      top_warnings: List[Warning]
      overall_score: float
  ```

**Files to modify:**
- `src/harness/core.py` (add warning aggregation)

**MIGRATION**: New reporting, existing code unaffected

---

#### P3.3: Add Warning Logging [P1]

- [ ] Integrate warnings into audit log:
  - Log warnings per campaign generation
  - Log warning histograms
  - Track warning trends over time
- [ ] Add warning fields to campaign manifest:
  - `warning_count: int`
  - `warning_score: float`
  - `warnings: List[Warning]` (optional, detailed)

**Files to modify:**
- `src/admin/audit.py` (add warning logging)
- `src/schema/campaign_models.py` (add warning fields)

**MIGRATION**: Add optional fields to manifest (default to 0/empty)

---

#### P3.4: Add Warning Dashboard [P1]

- [ ] Create warning view in admin dashboard:
  - Show warning statistics
  - Display warning trends
  - Filter by warning type/severity
- [ ] Add warning indicators to campaign list:
  - Color code by warning score
  - Show warning count badge

**Files to create:**
- `src/admin/templates/admin/warnings.html`

**Files to modify:**
- `src/admin/app.py` (add warnings route)
- `src/admin/templates/admin/campaigns.html` (add warning indicators)

**MIGRATION**: New dashboard view, existing views unchanged

---

### Phase 3 Win Condition

✅ Validators emit warnings with scores (not just pass/fail)  
✅ Warning threshold system functional  
✅ Warnings aggregated and reported  
✅ Admin dashboard shows warning statistics  
✅ Backward compatibility maintained

---

## Phase 4: Repair Loop

**Status**: Not Started  
**Priority**: P2 (Medium)  
**Estimated Time**: 5-6 days

### Goals

- Implement repair loop (generate → validate → repair → re-validate)
- Create patch plan generator from warnings
- Implement block-level repair (regenerate bad blocks)
- Add repair pass limit (prevent infinite loops)

### Tasks

#### P4.1: Implement Patch Plan Generator [P2]

- [ ] Create patch plan from warnings:
  - Identify blocks with errors
  - Generate repair instructions
  - Prioritize repairs (fix errors first, then warnings)
- [ ] Create `PatchPlan` model:
  ```python
  @dataclass
  class PatchPlan:
      block_id: str
      repair_type: str  # "regenerate", "rewrite", "remove"
      instructions: List[str]
      priority: int  # 0 = error, 1 = warn, 2 = info
  ```

**Files to create:**
- `src/harness/repair.py`

**MIGRATION**: New module, existing code unchanged

---

#### P4.2: Implement Block Regeneration [P2]

- [ ] Create repair function:
  - Regenerate specific blocks based on patch plan
  - Preserve concept set (if concept_trace available)
  - Apply repair instructions
- [ ] Integrate with existing generators:
  - Call generator with repair context
  - Replace only specified blocks

**Files to create:**
- `src/harness/repair.py` (add block regeneration)

**MIGRATION**: New repair function, generators called with repair context

---

#### P4.3: Implement Repair Loop [P2]

- [ ] Update harness to support repair mode:
  ```python
  def generate_with_repair(
      self,
      page_spec: PageSpec,
      generator_fn: Callable,
      max_repairs: int = 3
  ) -> Tuple[List[DraftBlock], List[Warning], float]:
      """Generate → validate → repair → re-validate loop."""
      draft = generator_fn(page_spec)
      
      for repair_pass in range(max_repairs):
          warnings = self.validate(draft)
          if self._warnings_acceptable(warnings):
              break  # Good enough
            
          patch_plan = self._create_patch_plan(warnings)
          draft = self._apply_repairs(draft, patch_plan, generator_fn)
      
      score = self.score(draft, warnings)
      return draft, warnings, score
  ```
- [ ] Add repair pass limit (prevent infinite loops)
- [ ] Log repair passes to audit log

**Files to modify:**
- `src/harness/core.py` (add repair loop method)

**MIGRATION**: New method, rank-only mode still available

---

#### P4.4: Test Repair Loop [P2]

- [ ] Create tests:
  - Test repair loop with bad input
  - Test repair pass limit
  - Test repair preserves meaning (concept set stable)
- [ ] Test repair improves scores

**Files to create:**
- `tests/test_repair.py`

**MIGRATION**: New tests only

---

### Phase 4 Win Condition

✅ Repair loop functional  
✅ Can regenerate bad blocks based on warnings  
✅ Repair preserves meaning (concept set stable)  
✅ Repair improves scores  
✅ Max repair passes enforced

---

## Backward Compatibility

### Compatibility Guarantees

1. **Harness is optional**: Feature flag allows disabling (default: disabled)
2. **Existing configs work**: Fallback to current configs if PolicyBundle/LexiconBundle missing
3. **Concept trace optional**: Works without concept_trace (empty list)
4. **Warnings non-breaking**: Warnings don't block generation (unless error severity)
5. **Repair loop optional**: Rank-only mode still available

### Migration Paths

#### Path 1: Gradual Adoption
1. Enable harness for test campaigns only
2. Monitor warnings, tune policies
3. Enable for all campaigns
4. Enable repair loop for critical campaigns

#### Path 2: Feature Flags
- `USE_HARNESS=false` (default) → existing behavior
- `USE_HARNESS=true` → harness enabled
- `HARNESS_MODE=rank_only` → rank-only (default)
- `HARNESS_MODE=repair` → repair loop enabled

#### Path 3: Config Versioning
- Support both `campaigns.yaml` (v0) and `policy_bundle_v1.yaml` (v1)
- Loader detects version, converts if needed
- Gradual migration of configs

---

## Migration Checklist

### Pre-Migration
- [ ] Create feature branch: `feature/semantic-harness`
- [ ] Document current behavior (baseline)
- [ ] Write regression tests (existing behavior)
- [ ] Review migration plan with team
- [ ] Set up feature flags

### Phase 1: Foundation
- [ ] P1.1: Create harness module structure
- [ ] P1.2: Implement PageSpec model
- [ ] P1.3: Implement text-level validators
- [ ] P1.4: Implement basic scoring
- [ ] P1.5: Create rank-only harness wrapper
- [ ] P1.6: Integrate harness with campaign generation
- [ ] P1.7: Create PolicyBundle v1 loader
- [ ] P1.8: Add harness tests
- [ ] Verify backward compatibility (all tests pass)
- [ ] Test harness disabled (existing behavior)

### Phase 2: Semantic Layer
- [ ] P2.1: Create Concept Registry
- [ ] P2.2: Map existing configs to concepts
- [ ] P2.3: Create Relations Graph
- [ ] P2.4: Enhance Lexicon Bundle
- [ ] P2.5: Add concept trace (optional)
- [ ] P2.6: Implement concept-level validators
- [ ] Verify backward compatibility (works without concepts)

### Phase 3: Warning System
- [ ] P3.1: Implement warning threshold system
- [ ] P3.2: Implement warning aggregation
- [ ] P3.3: Add warning logging
- [ ] P3.4: Add warning dashboard
- [ ] Verify warnings don't break existing flows

### Phase 4: Repair Loop
- [ ] P4.1: Implement patch plan generator
- [ ] P4.2: Implement block regeneration
- [ ] P4.3: Implement repair loop
- [ ] P4.4: Test repair loop
- [ ] Verify repair preserves meaning

### Post-Migration
- [ ] All tests passing (unit, integration, e2e)
- [ ] No regressions in output (compare before/after)
- [ ] Documentation updated
- [ ] Feature flags tested (enable/disable)
- [ ] Performance acceptable
- [ ] Code review completed
- [ ] Migration notes added to CHANGELOG.md

---

## Testing Strategy

### Unit Tests
- Test each validator independently
- Test scoring functions
- Test harness wrapper methods
- Test repair functions

### Integration Tests
- Test harness with real generators
- Test rank-only flow end-to-end
- Test repair loop end-to-end
- Test backward compatibility (harness disabled)

### Regression Tests
- Compare output before/after harness enabled
- Verify existing campaigns still work
- Verify admin dashboard still works

### Performance Tests
- Measure harness overhead (should be minimal)
- Measure repair loop impact (should be bounded)

---

## Rollback Plan

### If Harness Causes Issues

1. **Immediate Rollback**: Disable harness via feature flag
   ```bash
   export USE_HARNESS=false
   # Or set in config
   ```

2. **Code Rollback**: Revert to commit before harness
   ```bash
   git revert <commit-hash>
   ```

3. **Config Rollback**: Remove PolicyBundle/LexiconBundle, use existing configs

### Rollback Triggers

- Test failures
- Performance degradation > 20%
- Output quality regression
- Breaking changes in production

### Rollback Checklist

- [ ] Disable feature flag
- [ ] Verify existing behavior restored
- [ ] Monitor for 24 hours
- [ ] Investigate issue
- [ ] Fix issue
- [ ] Re-enable gradually

---

## Success Metrics

### Phase 1 Success
- ✅ Harness works in rank-only mode
- ✅ Feature flag allows disabling
- ✅ All existing tests pass
- ✅ No breaking changes

### Phase 2 Success
- ✅ Concept Registry functional
- ✅ Existing configs mapped to concepts
- ✅ Works without concepts (backward compatible)

### Phase 3 Success
- ✅ Warnings emit correctly
- ✅ Warning dashboard functional
- ✅ Warnings don't block generation

### Phase 4 Success
- ✅ Repair loop improves scores
- ✅ Repair preserves meaning
- ✅ Max repairs enforced

### Overall Success
- ✅ Content quality improves (measured by warning scores)
- ✅ Semantic drift reduced (measured by concept consistency)
- ✅ Maintainability improved (policies easier to tune)

---

## Notes

- **Incremental approach**: Each phase builds on previous, can stop at any phase
- **Backward compatibility**: Existing code continues working throughout migration
- **Feature flags**: Allow gradual rollout and easy rollback
- **Config versioning**: Support both old and new config formats
- **Testing**: Extensive testing at each phase ensures stability

---

**Last Updated**: 2026-01-15  
**Version**: 2.0  
**Status**: Planning Phase