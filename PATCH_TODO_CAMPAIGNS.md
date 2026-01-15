# PATCH_TODO_CAMPAIGNS.md — "Campaigns, Ads & Landing Pages for Noodle Shop Promotion"

## Status Summary

**Overall Progress**: 0% (0/142 tasks complete)

**Priority Breakdown**:
- ⏸️ P0 (Critical): 0% complete - Foundation tasks pending
- ⏸️ P1 (High): 0% complete - Core features pending
- ⏸️ P2 (Medium): 0% complete - Enhancements pending
- ⏸️ P3 (Low): 0% complete - Polish and documentation pending

**Current Status**:
- ⏸️ Planning phase - Design complete, implementation pending

---

## Goal (Campaigns Patch)

Enable campaign-based promotion system that generates:
- **Ad variations**: Multiple ad templates for promoting shops and menu items
- **Landing pages**: Campaign-specific landing pages with A/B test variations
- **Campaign management**: Config-driven campaigns that select and promote winners
- **A/B testing**: Framework for generating variations and tracking winners
- **Winner selection**: Use existing persona scoring to select top-performing shops/items

## Non-goals (keep for later)
- Real-time campaign analytics/tracking (MVP uses static manifest tracking)
- Payment integration or ad platform integration
- Dynamic campaign optimization (static generation only)
- Multi-language campaign content (EN only for MVP)
- Real user engagement metrics (synthetic/manifest-based only)

---

## Design Principles

### Keyword-Based Content Generation
Campaign content (headlines, CTAs, descriptions) is generated using keywords and phrases from existing configs:
- **phrase_templates.yaml**: Provides phrase templates for generating descriptive language
- **sentence_patterns.yaml**: Provides sentence patterns for building full sentences
- **seo_chips.yaml**: Provides keyword variants and semantic terms (via `select_seo_chips()`)
- **keyword_map.yaml**: Provides keyword expansion rules and modifiers

Content generators select the best matching keywords from these configs and use them to generate phrases and sentences, ensuring consistency with the rest of the system.

### Winner Tracking & Iteration
- Winners are tracked in the campaign manifest (`is_winner` field, `winner_variation_id`)
- **Winners apply to the next iteration**: When generating campaigns, the system loads previous winners from the manifest and promotes winning variations
- This enables iterative improvement: winning ads/landing pages are favored in subsequent runs
- Structure designed for future traffic simulation where the system can fine-tune itself based on performance data

---

## Execution Order (Dependency-Sorted)

### 🔄 PHASE 1: Campaign Config & Schema Foundation (P0 - BLOCKING)

**Estimated Time**: 4-6 hours  
**Dependencies**: None (can start immediately)

#### C1. Create campaign configuration file

- [ ] **C1.1**: Create `configs/campaigns.yaml` structure [P0]
  - [ ] Define top-level `campaigns:` array
  - [ ] Add campaign metadata structure (id, name, persona_id, target_keyword)
  - [ ] Add campaign_type enum ("shop_promotion", "item_promotion", "mixed")
  - [ ] Add selection configuration (method, top_n, min_score, filters)
  - [ ] Add A/B test configuration (enabled, variations_per_campaign, variation_types)
  - [ ] Add template references (ad_templates, landing_templates)
  - [ ] Add campaign metadata (start_date, end_date, tracking_id)
  - [ ] Add example campaign entries

- [ ] **C1.2**: Add campaign selection methods [P0]
  - [ ] Define "score_based" method (use persona scoring)
  - [ ] Define "top_k" method (select top N by score)
  - [ ] Define "random_sample" method (random selection from qualified)
  - [ ] Add min_score threshold support
  - [ ] Add hard filter support (area, price_band, etc.)

- [ ] **C1.3**: Add A/B test variation types [P1]
  - [ ] Define "headline_focus" variation (different headline styles)
  - [ ] Define "cta_style" variation (CTA button variations)
  - [ ] Define "social_proof" variation (review/testimonial emphasis)
  - [ ] Define "layout_style" variation (different page layouts)
  - [ ] Add variation configuration structure

**Win condition**: `configs/campaigns.yaml` loads without errors, all structure validated.

---

#### C2. Create campaign schema models

- [ ] **C2.1**: Create `src/schema/campaign_models.py` [P0]
  - [ ] Define `CampaignSelection` model (method, top_n, min_score, filters)
  - [ ] Define `ABTestConfig` model (enabled, variations_per_campaign, variation_types)
  - [ ] Define `CampaignConfig` model (all campaign fields)
  - [ ] Use Pydantic BaseModel with Field defaults
  - [ ] Add field validators for enums and constraints
  - [ ] Add model validators for cross-field validation

- [ ] **C2.2**: Create campaign variation models [P0]
  - [ ] Define `CampaignVariation` model (campaign_id, variation_id, variation_type, template)
  - [ ] Define `CampaignManifest` model (tracks all generated campaigns)
  - [ ] Define `CampaignWinner` model (for A/B test winner tracking)
  - [ ] Add serialization helpers (to_dict, to_json)

- [ ] **C2.3**: Add campaign config loader [P1]
  - [ ] Create `load_campaigns(config_path: str) -> List[CampaignConfig]`
  - [ ] Add validation helpers
  - [ ] Integrate with existing config loader pattern
  - [ ] Add error handling with helpful messages

**Win condition**: Models validate test campaigns, loader works without errors.

---

### 🔄 PHASE 2: Winner Selection & Campaign Logic (P0 - BLOCKING)

**Estimated Time**: 3-4 hours  
**Dependencies**: Phase 1 complete

#### C3. Campaign winner selection system

- [ ] **C3.1**: Create `src/pipeline/campaign_selector.py` [P0]
  - [ ] Create `select_shops_for_campaign(campaign: CampaignConfig, shops: List[Shop], persona: Persona) -> List[Shop]`
  - [ ] Implement "score_based" selection using `score_shop_for_persona()`
  - [ ] Implement "top_k" selection (score then take top N)
  - [ ] Implement "random_sample" selection (filter then random sample)
  - [ ] Add min_score filtering
  - [ ] Add hard filter support (area, price_band, service_style, etc.)
  - [ ] Return shops sorted by score (descending)

- [ ] **C3.2**: Add menu item selection [P0]
  - [ ] Create `select_items_for_campaign(campaign: CampaignConfig, shops: List[Shop], persona: Persona) -> List[MenuItem]`
  - [ ] Support shop-level selection (select shops first, then their items)
  - [ ] Support item-level selection (score items across all shops)
  - [ ] Filter by signature_dish flag (if campaign requires)
  - [ ] Filter by price_range (if specified)
  - [ ] Return items with shop context (which shop they belong to)

- [ ] **C3.3**: Add campaign scoring helpers [P1]
  - [ ] Create `score_shop_for_campaign(campaign: CampaignConfig, shop: Shop, persona: Persona) -> float`
  - [ ] Create `score_item_for_campaign(campaign: CampaignConfig, item: MenuItem, shop: Shop, persona: Persona) -> float`
  - [ ] Add campaign-specific weight modifiers
  - [ ] Add keyword matching boost (if target_keyword matches shop keywords)

**Win condition**: Campaign selector can select shops/items based on config, output validated.

---

### 🔄 PHASE 3: Ad Templates (P0 - BLOCKING)

**Estimated Time**: 3-4 hours  
**Dependencies**: Phase 1 & 2 complete

#### C4. Create ad template system

- [ ] **C4.1**: Create `templates/ads/` directory structure [P0]
  - [ ] Create base ad template (`ads/base_ad.html`)
  - [ ] Create shop promotion templates (`ads/shop_promotion_a.html`, `shop_promotion_b.html`, etc.)
  - [ ] Create item promotion templates (`ads/item_promotion_a.html`, `item_promotion_b.html`, etc.)
  - [ ] Follow existing template patterns (extend base/layout.html)

- [ ] **C4.2**: Create shop promotion ad templates [P0]
  - [ ] Template A: Headline-focused (emphasize shop name and key trait)
  - [ ] Template B: Social proof-focused (emphasize ratings and reviews)
  - [ ] Template C: Benefit-focused (emphasize persona benefits)
  - [ ] Each template includes: headline, description, CTA button, optional social proof
  - [ ] Use Jinja variables: `{{ shop }}`, `{{ campaign }}`, `{{ persona }}`, `{{ landing_url }}`

- [ ] **C4.3**: Create item promotion ad templates [P0]
  - [ ] Template A: Item name and description focus
  - [ ] Template B: Shop context + item focus
  - [ ] Template C: Signature dish emphasis
  - [ ] Include: item name, description, shop name, price_range, CTA

- [ ] **C4.4**: Add ad variation helpers [P1]
  - [ ] Create `src/render/ad_variations.py`
  - [ ] Add headline variation generator (different headline styles per variation_type)
  - [ ] Add CTA variation generator (different CTA text/styles)
  - [ ] Add social proof variation generator (different review emphasis)
  - [ ] Deterministic selection based on variation_id

**Win condition**: Ad templates render with all variables, variations work correctly.

---

### 🔄 PHASE 4: Landing Page Templates (P0 - BLOCKING)

**Estimated Time**: 4-5 hours  
**Dependencies**: Phase 3 complete

#### C5. Create landing page template system

- [ ] **C5.1**: Create campaign landing page templates [P0]
  - [ ] Create `templates/pages/campaign_landing_a.html`
  - [ ] Create `templates/pages/campaign_landing_b.html`
  - [ ] Create `templates/pages/campaign_landing_c.html`
  - [ ] Each extends `base/layout.html`
  - [ ] Include: campaign hero section, featured shops/items, CTA sections

- [ ] **C5.2**: Landing page variation A (headline-focused) [P0]
  - [ ] Large hero headline with campaign name
  - [ ] Campaign description
  - [ ] Featured shops/items grid (using shop_card.html or item cards)
  - [ ] Primary CTA section
  - [ ] Social proof section (optional)

- [ ] **C5.3**: Landing page variation B (social proof-focused) [P0]
  - [ ] Hero with testimonial/review emphasis
  - [ ] Ratings and review highlights
  - [ ] Featured shops/items with reviews shown
  - [ ] Trust signals section
  - [ ] CTA section

- [ ] **C5.4**: Landing page variation C (benefit-focused) [P0]
  - [ ] Hero with persona benefits
  - [ ] "Why this campaign" section
  - [ ] Feature comparison or highlights
  - [ ] Featured shops/items with benefit tags
  - [ ] Multiple CTA sections

- [ ] **C5.5**: Add landing page item cards [P1]
  - [ ] Create `templates/cards/item_card.html` (if not exists)
  - [ ] Include: item name, description, shop name, price_range, signature badge
  - [ ] Support campaign-specific styling

**Win condition**: Landing page templates render all variations, include all required sections.

---

### 🔄 PHASE 5: Campaign Generation Pipeline (P0 - BLOCKING)

**Estimated Time**: 5-6 hours  
**Dependencies**: Phases 1-4 complete

#### C6. Campaign generation pipeline

- [ ] **C6.1**: Create `src/pipeline/generate_campaigns.py` [P0]
  - [ ] Create CLI entrypoint using typer
  - [ ] Load campaign configs from `configs/campaigns.yaml`
  - [ ] Load personas, shops, keywords (reuse existing loaders)
  - [ ] Load phrase_templates, sentence_patterns, seo_chips (reuse existing loaders)
  - [ ] Load previous campaign manifest (if exists) to get winners for next iteration
  - [ ] For each campaign:
    - [ ] Select winners (shops/items) using campaign_selector
    - [ ] Generate ad variations
    - [ ] Generate landing page variations
    - [ ] Write output files

- [ ] **C6.2**: Implement campaign ad generation [P0]
  - [ ] For each selected shop/item:
    - [ ] Generate N ad variations (based on ab_test.variations_per_campaign)
    - [ ] Select ad template based on variation_type
    - [ ] Generate headlines using phrase_templates, sentence_patterns, seo_chips (select best matching keywords)
    - [ ] Generate CTAs using keyword/phrase configs
    - [ ] Generate descriptions using keyword/phrase configs
    - [ ] Apply variation-specific content (headline, CTA, social proof)
    - [ ] Render ad HTML
    - [ ] Write to `output/campaigns/{campaign_id}/ads/{variation_id}.html`

- [ ] **C6.3**: Implement landing page generation [P0]
  - [ ] For each campaign:
    - [ ] Generate N landing page variations
    - [ ] Select landing template based on variation_type
    - [ ] Populate with selected shops/items
    - [ ] Generate campaign descriptions using phrase_templates, sentence_patterns, seo_chips (select best matching keywords)
    - [ ] Generate headlines/CTAs using keyword/phrase configs
    - [ ] Apply campaign-specific content
    - [ ] Render landing page HTML
    - [ ] Write to `output/campaigns/{campaign_id}/landing/{variation_id}.html`

- [ ] **C6.4**: Create campaign manifest [P0]
  - [ ] Generate `output/campaigns/campaign_manifest.json`
  - [ ] Include: campaign_id, selected_shops, selected_items, variations, output_paths
  - [ ] Include metadata: generation_date, persona_id, selection_method, scores
  - [ ] JSON format for easy parsing

- [ ] **C6.5**: Integrate with existing pipeline [P1]
  - [ ] Add `--campaigns` flag to `generate_pages.py` (optional)
  - [ ] Or create separate command: `python -m src.pipeline.generate_campaigns`
  - [ ] Reuse existing template environment and helpers
  - [ ] Reuse existing URL generation functions

**Win condition**: Campaign generation command runs successfully, outputs all variations and manifest.

---

### 🔄 PHASE 6: A/B Test Framework (P1 - IMPORTANT)

**Estimated Time**: 3-4 hours  
**Dependencies**: Phase 5 complete

#### C7. A/B test variation system

- [ ] **C7.1**: Create variation generator [P1]
  - [ ] Create `src/render/campaign_variations.py` (extends/additional to `src/render/ad_variations.py`)
  - [ ] Implement `generate_headline_variations(campaign, shop, variation_count, phrase_templates, sentence_patterns, seo_chips) -> List[str]`
    - [ ] Select best matching keywords from configs (use persona's keyword_theme, seo_chips)
    - [ ] Generate variations using phrase_templates and sentence_patterns
  - [ ] Implement `generate_cta_variations(campaign, variation_count, phrase_templates, seo_chips) -> List[str]`
    - [ ] Use keyword/phrase configs to generate CTA variations
  - [ ] Implement `generate_social_proof_variations(campaign, shop, variation_count) -> List[Dict]`
  - [ ] Deterministic generation (seed-based)

- [ ] **C7.2**: Variation assignment logic [P1]
  - [ ] Assign variation_id deterministically (hash of campaign_id + shop/item_id + variation_index)
  - [ ] Ensure variations are consistent across runs (same seed)
  - [ ] Support variation tracking in manifest

- [ ] **C7.3**: Winner tracking structure [P1]
  - [ ] Add winner field to CampaignVariation model (already exists: `is_winner`)
  - [ ] Support manual winner marking in manifest
  - [ ] Track `winner_variation_id` in CampaignManifestEntry (already exists)
  - [ ] Generate winner summary in manifest
  - [ ] Structure manifest to support loading winners for next iteration

- [ ] **C7.4**: Winner loading and application [P1]
  - [ ] Create function to load previous campaign manifest
  - [ ] Load winners from previous manifest (`winner_variation_id`, `is_winner=True`)
  - [ ] Apply winners in next iteration: prioritize winning variations when generating new campaigns
  - [ ] Support promoting winning ad/landing page variations in subsequent runs
  - [ ] Structure for future traffic simulation integration

**Win condition**: Variations generate deterministically, winner tracking works, winners load and apply to next iteration.

---

### 🔄 PHASE 7: URL & SEO Integration (P1 - IMPORTANT)

**Estimated Time**: 2-3 hours  
**Dependencies**: Phase 5 complete

#### C8. Campaign URL structure

- [ ] **C8.1**: Extend URL functions [P1]
  - [ ] Add `campaign_ad_url(campaign_id: str, variation_id: str) -> str` to `src/seo/urls.py`
  - [ ] Add `campaign_landing_url(campaign_id: str, variation_id: str) -> str`
  - [ ] URL pattern: `/campaigns/{campaign_id}/ads/{variation_id}.html`
  - [ ] URL pattern: `/campaigns/{campaign_id}/landing/{variation_id}.html`

- [ ] **C8.2**: Add campaign pages to sitemap [P1]
  - [ ] Update `src/seo/sitemap.py` to include campaign URLs
  - [ ] Add campaign landing pages to sitemap
  - [ ] Optional: exclude ad variations from sitemap (ads-only, no-index)

- [ ] **C8.3**: SEO metadata for campaigns [P1]
  - [ ] Generate meta descriptions for landing pages (reuse existing meta_generator)
  - [ ] Generate optimized titles (reuse existing title_optimizer)
  - [ ] Add campaign-specific structured data (optional)

**Win condition**: Campaign URLs work, sitemap includes campaigns, SEO metadata generated.

---

### 🔄 PHASE 8: Quality Gates & Validation (P1 - IMPORTANT)

**Estimated Time**: 2-3 hours  
**Dependencies**: Phase 5 complete

#### C9. Campaign quality checks

- [ ] **C9.1**: Campaign validation [P1]
  - [ ] Validate campaign configs (all required fields present)
  - [ ] Validate template references exist
  - [ ] Validate persona_id references exist
  - [ ] Validate selection criteria (top_n > 0, min_score in range)

- [ ] **C9.2**: Campaign output validation [P1]
  - [ ] Check all variations generated (count matches config)
  - [ ] Check all templates rendered successfully
  - [ ] Check manifest is valid JSON
  - [ ] Check output files exist

- [ ] **C9.3**: Campaign uniqueness checks [P2]
  - [ ] Check ad variations are different (not duplicates)
  - [ ] Check landing page variations are different
  - [ ] Optional: similarity scoring between variations

**Win condition**: Validation catches config errors, output validation works.

---

### 🔄 PHASE 9: Documentation & Examples (P2 - ENHANCEMENT)

**Estimated Time**: 2-3 hours  
**Dependencies**: Phase 5 complete

#### C10. Campaign documentation

- [ ] **C10.1**: Update `docs/CONFIGS.md` [P2]
  - [ ] Document `campaigns.yaml` structure
  - [ ] Document selection methods
  - [ ] Document A/B test configuration
  - [ ] Add examples

- [ ] **C10.2**: Create campaign usage guide [P2]
  - [ ] Create `docs/CAMPAIGNS.md`
  - [ ] Document how to create campaigns
  - [ ] Document how to generate campaigns
  - [ ] Document A/B testing workflow
  - [ ] Document winner selection process

- [ ] **C10.3**: Add example campaigns [P2]
  - [ ] Add 2-3 example campaigns to `configs/campaigns.yaml`
  - [ ] Include shop_promotion example
  - [ ] Include item_promotion example
  - [ ] Include mixed campaign example

**Win condition**: Documentation complete, examples work.

---

### 🔄 PHASE 10: Testing (P2 - ENHANCEMENT)

**Estimated Time**: 3-4 hours  
**Dependencies**: Phase 5 complete

#### C11. Campaign tests

- [ ] **C11.1**: Test campaign config loading [P2]
  - [ ] Test valid campaign config loads
  - [ ] Test invalid configs fail with helpful errors
  - [ ] Test all selection methods

- [ ] **C11.2**: Test winner selection [P2]
  - [ ] Test score_based selection
  - [ ] Test top_k selection
  - [ ] Test random_sample selection
  - [ ] Test filtering (min_score, hard_filters)

- [ ] **C11.3**: Test template rendering [P2]
  - [ ] Test ad templates render with all variables
  - [ ] Test landing page templates render
  - [ ] Test variation generation

- [ ] **C11.4**: Test campaign generation pipeline [P2]
  - [ ] Test full campaign generation
  - [ ] Test manifest generation
  - [ ] Test output file creation

**Win condition**: All tests pass, coverage adequate.

---

## Implementation Order (Full Plan)

1. **Phase 1 - Foundation (P0)**: C1.1-C1.2, C2.1-C2.2 (Config & Schema)
2. **Phase 2 - Selection Logic (P0)**: C3.1-C3.2 (Winner Selection)
3. **Phase 3 - Ad Templates (P0)**: C4.1-C4.3 (Ad System)
4. **Phase 4 - Landing Pages (P0)**: C5.1-C5.4 (Landing Page System)
5. **Phase 5 - Pipeline (P0)**: C6.1-C6.5 (Generation Pipeline)
6. **Phase 6 - A/B Testing (P1)**: C7.1-C7.4 (Variation System)
7. **Phase 7 - SEO Integration (P1)**: C8.1-C8.3 (URLs & SEO)
8. **Phase 8 - Quality (P1)**: C9.1-C9.2 (Validation)
9. **Phase 9 - Documentation (P2)**: C10.1-C10.3 (Docs & Examples)
10. **Phase 10 - Testing (P2)**: C11.1-C11.4 (Test Suite)

---

## Quick Reference: Task Counts

- **P0 (Critical Priority)**: 25 tasks (Foundation, Selection, Templates, Pipeline)
- **P1 (High Priority)**: 19 tasks (A/B Testing, SEO, Quality, Helpers)
- **P2 (Medium Priority)**: 11 tasks (Documentation, Testing)
- **P3 (Low Priority)**: 0 tasks
- **Total**: 55 core tasks (143+ subtasks)

---

**Last Updated**: 2026-01-13  
**Focus**: Start with Phase 1 (Foundation) - Config & Schema models

---

## Critical Path Items

1. **C1.1** - Campaign config structure (blocks everything)
2. **C2.1** - Schema models (blocks selection logic)
3. **C3.1** - Winner selection (blocks generation)
4. **C4.1-C4.2** - Ad templates (blocks ad generation)
5. **C5.1-C5.2** - Landing templates (blocks landing generation)
6. **C6.1-C6.4** - Generation pipeline (MVP completion)

**Win Condition**: Can generate campaigns with ads and landing pages, manifest tracks all variations.
