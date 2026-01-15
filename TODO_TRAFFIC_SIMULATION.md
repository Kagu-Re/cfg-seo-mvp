# TODO: Traffic Simulation & Winner System

## Overview
Implement traffic simulation for A/B testing campaigns, determine winners based on ad clicks + CTA clicks, and promote winning keywords to next generation with fuzzy variation.

## Status: Not Started

---

## Phase 1: Configuration Setup

### C1. Add Traffic Simulation Config
- [ ] Add `traffic_simulation` section to `configs/site.yaml`
  - [ ] `enabled: true`
  - [ ] `min_sample_size: 100`
  - [ ] `impressions_per_variation: 1000`
  - [ ] `impressions_variance: 0.2`
  - [ ] `ad_ctr` (min, max, mean)
  - [ ] `landing_ctr` (min, max, mean)
  - [ ] `conversion_rate` (min, max, mean)
  - [ ] `winner_criteria: "total_clicks"`
  - [ ] `combined_score_weights` (if using combined criteria)
  - [ ] `keyword_promotion.enabled: true`
  - [ ] `keyword_promotion.boost_multiplier: 2.0`
  - [ ] `keyword_promotion.max_promoted_keywords: 10`
  - [ ] `keyword_promotion.fuzzy_variation: 0.3` (30% new, 70% winners)

**Files**: `configs/site.yaml`

---

## Phase 2: Traffic Simulator Core

### C2. Create Traffic Simulator Module
- [ ] Create `src/pipeline/traffic_simulator.py`
- [ ] Implement `simulate_traffic()` function
  - [ ] Generate impressions per variation (with variance)
  - [ ] Simulate ad clicks based on CTR ranges
  - [ ] Simulate CTA clicks (for landing pages and ad click-throughs)
  - [ ] Calculate total_clicks = ad_clicks + cta_clicks
  - [ ] Simulate conversions based on conversion_rate
  - [ ] Calculate metrics: ad_ctr, landing_ctr, conversion_rate
  - [ ] Return metrics dict: `variation_id -> metrics`
  - [ ] Deterministic (seed-based) for reproducibility

- [ ] Implement `determine_winners()` function
  - [ ] Filter variations by min_sample_size (100 impressions)
  - [ ] Group variations by campaign_id
  - [ ] For each campaign, select winner based on `total_clicks` (ad_clicks + cta_clicks)
  - [ ] Return dict: `campaign_id -> winner_variation_id`
  - [ ] Handle edge cases (no qualified variations, ties)

- [ ] Implement `extract_winning_keywords()` function
  - [ ] Load campaigns config to get target_keywords
  - [ ] For each winning variation, extract:
    - [ ] Campaign target_keyword
    - [ ] Keywords from headline (if parseable)
    - [ ] SEO chips used (if trackable)
  - [ ] Group by persona_id
  - [ ] Return dict: `persona_id -> [winning_keywords]`
  - [ ] Limit to max_promoted_keywords per persona

- [ ] Implement `update_manifest_with_winners()` function
  - [ ] Update variation.metrics with simulation results
  - [ ] Set variation.is_winner = True for winners
  - [ ] Update entry.winner_variation_id
  - [ ] Save updated manifest to file
  - [ ] Return updated CampaignManifest

**Files**: `src/pipeline/traffic_simulator.py`

---

## Phase 3: Keyword Promotion System

### C3. Load and Store Winning Keywords
- [ ] Create function to load winning keywords from manifest
  - [ ] `_load_winning_keywords(manifest_path: Path) -> Dict[str, List[str]]`
  - [ ] Extract from previous manifest entries with winners
  - [ ] Group by persona_id
  - [ ] Return persona_id -> [keywords]

- [ ] Store winning keywords in manifest or separate file
  - [ ] Option A: Add to CampaignManifestEntry
  - [ ] Option B: Create separate `winning_keywords.json`
  - [ ] Decision: Use manifest for simplicity

**Files**: `src/pipeline/generate_campaigns.py`, `src/schema/campaign_models.py`

### C4. Integrate Keyword Promotion in Generation
- [ ] Modify `_generate_headline()` to use winning keywords
  - [ ] Load winning keywords for persona
  - [ ] Apply boost_multiplier to winning keywords in SEO chip selection
  - [ ] Use fuzzy_variation ratio (70% winners, 30% new)
  - [ ] Prefer winning keywords when generating headlines

- [ ] Modify `_generate_cta()` to use winning keywords
  - [ ] Load winning keywords for persona
  - [ ] Apply boost to winning phrases
  - [ ] Use fuzzy variation for CTA text

- [ ] Update headline/CTA generation calls
  - [ ] Pass winning_keywords dict to generation functions
  - [ ] Ensure backward compatibility (None handling)

**Files**: `src/pipeline/generate_campaigns.py`

---

## Phase 4: CLI Command

### C5. Create Traffic Simulation CLI
- [ ] Create `src/pipeline/simulate_traffic.py`
- [ ] Implement CLI command using typer
  - [ ] `--manifest` path to campaign manifest
  - [ ] `--config` path to site config (for traffic_simulation settings)
  - [ ] `--out` output directory (for updated manifest)
  - [ ] `--seed` random seed (optional, default from config)
  - [ ] `--verbose` verbose output
  - [ ] `--quiet` quiet mode

- [ ] Command flow:
  1. Load manifest
  2. Load traffic_simulation config from site.yaml
  3. Run `simulate_traffic()`
  4. Run `determine_winners()`
  5. Run `extract_winning_keywords()`
  6. Run `update_manifest_with_winners()`
  7. Print summary (winners, metrics, promoted keywords)

**Files**: `src/pipeline/simulate_traffic.py`

---

## Phase 5: Integration with Campaign Generation

### C6. Integrate Winner System in Campaign Generation
- [ ] Modify campaign generation to load winning keywords
  - [ ] Load previous manifest
  - [ ] Extract winning keywords
  - [ ] Pass to headline/CTA generation

- [ ] Ensure iterative optimization works
  - [ ] Generation 1: No winners, use default keywords
  - [ ] Run simulation → determine winners
  - [ ] Generation 2: Use winning keywords (70%) + new (30%)
  - [ ] Run simulation → determine new winners
  - [ ] Generation 3: Use new winners + previous winners

**Files**: `src/pipeline/generate_campaigns.py`

---

## Phase 6: Testing & Validation

### C7. Test Traffic Simulation
- [ ] Test `simulate_traffic()` with sample manifest
  - [ ] Verify metrics are generated
  - [ ] Verify deterministic with same seed
  - [ ] Verify min_sample_size filtering

- [ ] Test `determine_winners()`
  - [ ] Verify winners selected by total_clicks
  - [ ] Verify min_sample_size enforcement
  - [ ] Test edge cases (ties, no qualified variations)

- [ ] Test `extract_winning_keywords()`
  - [ ] Verify keywords extracted correctly
  - [ ] Verify persona grouping
  - [ ] Verify max_promoted_keywords limit

- [ ] Test `update_manifest_with_winners()`
  - [ ] Verify manifest updated correctly
  - [ ] Verify metrics saved
  - [ ] Verify winner flags set

### C8. Test Keyword Promotion
- [ ] Test keyword loading from manifest
- [ ] Test boost_multiplier application
- [ ] Test fuzzy_variation ratio (70/30 split)
- [ ] Test iterative generation (Gen 1 → Sim → Gen 2)

### C9. End-to-End Test
- [ ] Generate campaigns (Gen 1)
- [ ] Run traffic simulation
- [ ] Verify winners determined
- [ ] Generate campaigns (Gen 2) with winners
- [ ] Verify winning keywords are promoted
- [ ] Verify new variations include fuzzy keywords

**Files**: `tests/test_traffic_simulation.py` (new test file)

---

## Phase 7: Documentation

### C10. Documentation
- [ ] Document traffic_simulation config in `docs/CONFIGS.md`
- [ ] Create `docs/TRAFFIC_SIMULATION.md` guide
  - [ ] How to run simulation
  - [ ] How winners are determined
  - [ ] How keyword promotion works
  - [ ] Iterative optimization workflow
- [ ] Add examples to `configs/site.yaml` comments

**Files**: `docs/TRAFFIC_SIMULATION.md`, `docs/CONFIGS.md`

---

## Implementation Order

1. **Phase 1**: Configuration (C1)
2. **Phase 2**: Core simulator (C2)
3. **Phase 3**: Keyword promotion (C3, C4)
4. **Phase 4**: CLI command (C5)
5. **Phase 5**: Integration (C6)
6. **Phase 6**: Testing (C7, C8, C9)
7. **Phase 7**: Documentation (C10)

---

## Key Design Decisions

### Winner Criteria
- **Primary metric**: `total_clicks` = `ad_clicks + cta_clicks`
- **Minimum sample size**: 100 impressions before declaring winner
- **Deterministic**: Seed-based for reproducibility

### Keyword Promotion
- **Boost multiplier**: Configurable (default 2.0x)
- **Fuzzy variation**: 30% new keywords, 70% from winners
- **Max promoted**: 10 keywords per persona

### Iterative Optimization
- Winners from Gen N → influence Gen N+1
- Keep winning combinations, fuzz with new keywords
- Continuous improvement cycle

---

## Files to Create/Modify

### New Files
- `src/pipeline/traffic_simulator.py` - Core simulation logic
- `src/pipeline/simulate_traffic.py` - CLI command
- `tests/test_traffic_simulation.py` - Tests
- `docs/TRAFFIC_SIMULATION.md` - Documentation

### Modified Files
- `configs/site.yaml` - Add traffic_simulation config
- `src/pipeline/generate_campaigns.py` - Integrate keyword promotion
- `src/schema/campaign_models.py` - Add winning_keywords field (if needed)
- `docs/CONFIGS.md` - Document new config section

---

## Success Criteria

- [ ] Traffic simulation generates realistic metrics
- [ ] Winners determined correctly by total_clicks
- [ ] Manifest updated automatically with winners
- [ ] Winning keywords extracted and stored
- [ ] Next generation uses winning keywords (70%) + new (30%)
- [ ] Iterative optimization cycle works (Gen 1 → Sim → Gen 2 → Sim → Gen 3)
- [ ] CLI command works end-to-end
- [ ] All tests pass

---

**Last Updated**: 2026-01-14  
**Status**: Ready to implement
