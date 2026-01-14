# PATCH_TODO_v4 — Remaining Tasks

## Status Summary

**Overall Progress**: ~30% (49/163 tasks complete)

**Priority Breakdown**:
- ✅ P0 (Critical): 100% complete (5/5) - SEO foundation complete
- 🔄 P1 (High): ~40% complete (14/35) - Core enhancements in progress
- ⏸️ P2 (Medium): 0% complete - Quality improvements pending
- ⏸️ P3 (Low): 0% complete - Optional enhancements and documentation

**Completed Phases**:
- ✅ Phase 0: Foundation (baseline, benchmarks)
- ✅ Phase 1: SEO Foundation (meta descriptions, structured data, titles)
- ✅ Phase 2: Keyword Integration (SEO chips, keyword weaving)
- ✅ Phase 3: Documentation (config structures, usage guide)
- ✅ Phase 4: Persona Language (shop & menu descriptions)

---

## Execution Order (Dependency-Sorted)

### 🔄 PHASE 5: Developer Experience (P1 - IN PROGRESS)

**Estimated Time**: 4-6 hours  
**Dependencies**: None (can start immediately)

#### D1. Improve validation and error messages
- [ ] **D1.2**: Improve quality gate error messages [P1]
  - [ ] Show specific examples of what failed (e.g., "Keyword 'noodles' appears 15 times in page X")
  - [ ] Add actionable suggestions (e.g., "Reduce keyword usage by 30%")
  - [ ] Show diff/preview of suggested fixes
  - [ ] Group related errors together
  - [ ] Add severity levels (critical, warning, info)

- [ ] **D1.3**: Add config validation CLI tool [P1]
  - [ ] Create `scripts/validate_configs.py` standalone tool
  - [ ] Validate all configs at once
  - [ ] Show which configs reference each other
  - [ ] Check for unused config keys (with `--strict` flag)
  - [ ] Validate cross-config consistency
  - [ ] Export validation report as JSON
  - [ ] Add `--fix` mode to auto-fix common issues (with confirmation)

- [ ] **D1.4**: Add config validation to CI/CD [P2]
  - [ ] Create pre-commit hook for config validation
  - [ ] Add config validation to GitHub Actions (if applicable)
  - [ ] Ensure validation runs on config changes
  - [ ] Document CI/CD integration

- [ ] **D1.5**: Add config schema documentation [P2]
  - [ ] Generate schema docs from Pydantic models
  - [ ] Include JSON schema export
  - [ ] Add schema validation examples
  - [ ] Document schema structure

- [ ] **D1.6**: Add custom exception classes [P2]
  - [ ] Create `src/exceptions.py` with custom exceptions
  - [ ] Add `ConfigError` with file path and line number
  - [ ] Add `ValidationError` with context and suggestions
  - [ ] Add `TemplateError` with template name and variable info
  - [ ] Add `GenerationError` with generation context
  - [ ] Update error handling to use custom exceptions
  - [ ] Add error recovery suggestions to exceptions

#### D2. Testing improvements
- [ ] **D2.2**: Add pytest configuration [P1]
  - [ ] Create `pytest.ini` or add to `pyproject.toml`
  - [ ] Configure test discovery patterns
  - [ ] Add markers for slow/fast tests (`@pytest.mark.slow`, `@pytest.mark.fast`)
  - [ ] Configure coverage settings
  - [ ] Add test timeout settings
  - [ ] Document pytest usage in docs/DEVELOPER_GUIDE.md

- [ ] **D2.3**: Add test fixtures [P1]
  - [ ] Create `tests/conftest.py` with common fixtures
  - [ ] Add `shop_fixture` for generating test shops
  - [ ] Add `config_fixture` for loading test configs
  - [ ] Add `persona_fixture` for test personas
  - [ ] Add `template_fixture` for template rendering
  - [ ] Document fixtures in test documentation

- [ ] **D2.4**: Add test coverage reporting [P1]
  - [ ] Add `pytest-cov` to requirements.txt
  - [ ] Configure coverage in pytest.ini
  - [ ] Add `make test-coverage` command (see D3.1)
  - [ ] Generate HTML coverage reports
  - [ ] Set minimum coverage threshold (e.g., 80%)

- [ ] **D2.5**: Add config generation examples [P2]
  - [ ] Create example configs for common use cases
  - [ ] Add test fixtures for different config scenarios
  - [ ] Document how to extend configs
  - [ ] Add examples to documentation

#### D3. Developer workflow and tooling
- [x] **D3.3**: Add CLI help examples [P1] ✅
  - [x] Add usage examples to all command help text ✅
  - [x] Show common use cases in help output ✅
  - [x] Add `--examples` flag to show extended examples ✅
  - [ ] Document examples in README.md (pending)

- [ ] **D3.4**: Create dev helper script [P2]
  - [ ] Create `scripts/dev.py` with interactive commands
  - [ ] Add `dev validate-configs` → validate all configs
  - [ ] Add `dev watch-configs` → watch config files and re-validate on change
  - [ ] Add `dev preview-template <template> <context.json>` → preview template rendering
  - [ ] Add `dev inspect-output <page.html>` → analyze generated page
  - [ ] Add `dev compare-runs <old> <new>` → diff outputs between runs
  - [ ] Document dev script in docs/DEVELOPER_GUIDE.md

- [ ] **D3.5**: Add command aliases [P2]
  - [ ] Add `gen` alias for `generate_pages`
  - [ ] Add `qa` alias for `run_all` (quality gates)
  - [ ] Add `validate` alias for validation commands
  - [ ] Update help text to show aliases

#### D4. Debugging and observability
- [ ] **D4.1**: Add debug mode [P1]
  - [ ] Add `--debug` flag to all CLI commands
  - [ ] Enable verbose logging (DEBUG level)
  - [ ] Save intermediate state to `debug/` directory
  - [ ] Log all config loads with file paths
  - [ ] Show random seed used for generation
  - [ ] Log all template rendering attempts
  - [ ] Add debug output formatting (structured logs)

- [ ] **D4.2**: Add logging configuration [P1]
  - [ ] Create `src/logging_config.py` with logging setup
  - [ ] Configure log levels (DEBUG, INFO, WARNING, ERROR)
  - [ ] Add file logging option (`--log-file`)
  - [ ] Format logs with timestamps and context
  - [ ] Add log rotation for file logs
  - [ ] Document logging in DEVELOPER_GUIDE.md

- [ ] **D4.3**: Add generation statistics [P1]
  - [ ] Track time per page generation
  - [ ] Track config usage frequency
  - [ ] Track template rendering stats
  - [ ] Track persona/keyword distribution
  - [ ] Show statistics summary at end of generation
  - [ ] Export statistics as JSON
  - [ ] Add `--stats` flag to show detailed stats

- [ ] **D4.4**: Add output inspection tool [P2]
  - [ ] Create `scripts/inspect_output.py`
  - [ ] Analyze generated HTML pages
  - [ ] Show template variables used
  - [ ] Check for missing variables
  - [ ] Validate HTML structure
  - [ ] Show keyword density per page
  - [ ] Export analysis as JSON

- [ ] **D4.5**: Add comparison tool [P2]
  - [ ] Create `scripts/compare_runs.py`
  - [ ] Compare outputs between two runs
  - [ ] Show diff of generated pages
  - [ ] Highlight changes in content
  - [ ] Compare quality gate results
  - [ ] Export comparison report

#### D5. Development environment setup
- [ ] **D5.1**: Add code formatting configuration [P1]
  - [ ] Add `ruff` or `black` to requirements.txt
  - [ ] Create `ruff.toml` or `pyproject.toml` with formatting rules
  - [ ] Add `make format` command to format code
  - [ ] Add `make lint` command to check formatting
  - [ ] Document formatting standards in docs/DEVELOPER_GUIDE.md

- [ ] **D5.2**: Create development setup script [P1]
  - [ ] Create `scripts/setup_dev.sh` (and `.bat` for Windows)
  - [ ] Setup virtual environment
  - [ ] Install dependencies
  - [ ] Install pre-commit hooks
  - [ ] Run initial validation
  - [ ] Show setup completion message
  - [ ] Document setup process in README.md

- [ ] **D5.3**: Add type checking configuration [P2]
  - [ ] Add `mypy` to requirements.txt (optional)
  - [ ] Create `mypy.ini` with type checking rules
  - [ ] Add `make typecheck` command
  - [ ] Start with gradual adoption (check specific modules)
  - [ ] Document type checking in DEVELOPER_GUIDE.md

- [ ] **D5.4**: Add parallel test execution [P2]
  - [ ] Add `pytest-xdist` to requirements.txt
  - [ ] Configure parallel execution in pytest.ini
  - [ ] Add `make test-parallel` command
  - [ ] Document parallel testing in DEVELOPER_GUIDE.md
  - [ ] Ensure tests are thread-safe

---

### 🟢 PHASE 6: SEO Enhancements (P1 - HIGH PRIORITY)

**Estimated Time**: 8-12 hours  
**Dependencies**: Phase 1 complete (G1.1, G2.1)

#### G1. Meta tags and descriptions
- [ ] **G1.3**: Add Open Graph tags [P1] ⚠️ **DEPENDS ON G1.1** (must complete G1.1 first)
  - [ ] Generate og:title, og:description, og:type tags
  - [ ] Add og:image (site logo or default image)
    - [ ] Create default image asset or use site logo
    - [ ] Document image requirements (1200x630px recommended)
    - [ ] Add image path to site config or use absolute URL
  - [ ] Add og:url for canonical URLs
  - [ ] **MIGRATION**: Add optional integration with try/except fallback
    - [ ] Catch errors if meta_description missing (fallback to title)
    - [ ] Handle missing image gracefully (optional og:image)
  - [ ] Integrate into layout template
  - [ ] Test social sharing previews (use Facebook Debugger, Twitter Card Validator)

#### G2. Structured data (JSON-LD)
- [ ] **G2.2**: Implement Restaurant/FoodEstablishment schema [P1]
  - [ ] Add Restaurant schema to shop pages
  - [ ] Include menu items, signature dishes
  - [ ] Add servesCuisine, priceRange properties
  - [ ] Link to menu items with MenuItem schema
  - [ ] Test schema validation

- [ ] **G2.3**: Add BreadcrumbList schema [P1]
  - [ ] Generate breadcrumb schema for all pages
  - [ ] Include home → persona → keyword → shop hierarchy
  - [ ] Integrate into layout template
  - [ ] Test breadcrumb display in search results

#### G3. Keyword integration and semantic expansion
- [ ] **G3.3**: Semantic keyword expansion [P2]
  - [ ] Create semantic keyword mapping (LSI keywords)
  - [ ] Add related terms to content generation
  - [ ] Include contextually relevant synonyms
  - [ ] Test semantic keyword integration
  - [ ] Document semantic keyword strategy

---

### 🔵 PHASE 7: Content Enhancement (P1-P2)

**Estimated Time**: 10-14 hours  
**Dependencies**: Phase 2 complete (G3.1, G3.2) - SEO chips available

#### H1. FAQ sections and related content
- [ ] **H1.1**: Generate FAQ sections [P1]
  - [ ] Create `src/seo/faq_generator.py` for FAQ generation
  - [ ] Generate 3-5 FAQs per keyword page
  - [ ] Use "People Also Ask" style questions
  - [ ] Include keywords naturally in Q&A
  - [ ] **OPTIONAL**: Use G3.1 SEO chips for keyword-rich Q&A (if available)
  - [ ] **MIGRATION**: Add `faqs: Optional[List] = None` to page context
  - [ ] **MIGRATION**: Integrate with try/except fallback
    - [ ] Catch `ImportError` if faq_generator module missing
    - [ ] Catch `ValueError` if FAQ generation fails
    - [ ] Fallback to empty list (no FAQs)
    - [ ] Log warnings on fallback
  - [ ] **MIGRATION**: Update template with conditional `{% if page.faqs %}`
  - [ ] **MIGRATION**: Test pages render without FAQs
  - [ ] Add FAQ schema (FAQPage JSON-LD)
  - [ ] Integrate into feed page template

- [ ] **H1.2**: Add related terms sections [P2]
  - [ ] Generate "Related Terms" or "You Might Also Like" sections
  - [ ] Link to semantically related keywords
  - [ ] Include internal links with keyword-rich anchor text
  - [ ] Test related content relevance

- [ ] **H1.3**: Content expansion for depth [P2]
  - [ ] Expand shop descriptions with more detail
  - [ ] Add "Why This Fits" expanded explanations
  - [ ] Include tips and recommendations sections
  - [ ] Test content depth and value

#### H2. Event-driven content sequences
- [ ] **H2.1**: Implement content sequence generator [P2]
  - [ ] Create `src/seo/content_sequences.py`
  - [ ] Define event types (opening, context, features, details, conclusion)
  - [ ] Generate content as narrative flow
  - [ ] Integrate keywords into each event
  - [ ] Test sequence naturalness and flow

- [ ] **H2.2**: Add sequence patterns to configs [P2]
  - [ ] Create `configs/content_sequences.yaml`
  - [ ] **MIGRATION**: Add version field to config (version: "1.0") for consistency
  - [ ] Define sequence templates per persona
  - [ ] Add event-specific chip selection rules
  - [ ] Test different sequence variations

- [ ] **H2.3**: Persona-aware sequences [P2]
  - [ ] Customize sequences by persona
  - [ ] Apply persona language style to sequences
  - [ ] Test persona-specific sequence quality

---

### 🟡 PHASE 8: Documentation (P1-P2)

**Estimated Time**: 6-8 hours  
**Dependencies**: Can run in parallel with other phases

#### B2. Create usage guide
- [ ] **B2.2**: Update docs/STAGES.md if needed [P2]
  - [ ] Note config expansion in relevant stages
  - [ ] Update win conditions if changed
  - [ ] Add config validation step to stages
  - [ ] Document config-based generation in stage descriptions

- [ ] **B2.3**: Create docs/DEVELOPER_GUIDE.md [P1]
  - [ ] Document common workflows
  - [ ] Explain how to add new configs
  - [ ] Document debugging tips
  - [ ] Include architecture overview
  - [ ] Add troubleshooting section
  - [ ] Document all available tools and scripts
  - [ ] Include code examples
  - [ ] Document Makefile commands
  - [ ] Document dev script usage

- [ ] **B2.4**: Create docs/TROUBLESHOOTING.md [P1]
  - [ ] Document common errors and solutions
  - [ ] Add FAQ section
  - [ ] Include error message explanations
  - [ ] Add "How to report bugs" section
  - [ ] Document known issues and workarounds

- [ ] **B2.5**: Create docs/ARCHITECTURE.md [P2]
  - [ ] Document data flow diagram
  - [ ] Explain component relationships
  - [ ] Document key design decisions
  - [ ] Show module dependencies
  - [ ] Include sequence diagrams for key flows

- [ ] **B2.6**: Create config examples [P1]
  - [ ] Create `configs/examples/` directory
  - [ ] Add example configs for common use cases
  - [ ] Add commented examples showing best practices
  - [ ] Add minimal working examples
  - [ ] Link examples in documentation

---

### 🟣 PHASE 9: Pattern System Enhancements (P2)

**Estimated Time**: 6-8 hours  
**Dependencies**: None (independent)

#### C1. Advanced placeholder features
- [ ] **C1.1**: Add more placeholder filters [P2]
  - [ ] Add pluralize filter ({{noun|pluralize}})
  - [ ] Add singularize filter
  - [ ] Add uppercase_first filter
  - [ ] Add truncate filter ({{text|truncate:20}})
  - [ ] Update placeholder substitution function
  - [ ] Add tests for new filters

- [ ] **C1.2**: Add conditional pattern support [P3]
  - [ ] Research conditional pattern syntax (e.g., {{if var}}...{{endif}})
  - [ ] Implement conditional pattern parser
  - [ ] Add tests for conditional patterns
  - [ ] Document conditional pattern usage

- [ ] **C1.3**: Add pattern validation for referenced variables [P2]
  - [ ] Check referenced variables exist in context
  - [ ] Provide clear error messages for missing variables
  - [ ] Add validation to CLI tool
  - [ ] Add tests for variable validation

---

### 🟠 PHASE 10: Advanced Chip System (P2)

**Estimated Time**: 8-10 hours  
**Dependencies**: Phase 2 complete (G3.1)

#### I1. Multi-dimensional chips
- [ ] **I1.1**: Enhance chip system with metadata [P2]
  - [ ] Add intensity, persona_weights, semantic_tags to chips
  - [ ] Create co-occurrence rules (avoid/prefer relationships)
  - [ ] Update chip selection to use metadata
  - [ ] Test chip selection with weights

- [ ] **I1.2**: Implement weighted chip selection [P2]
  - [ ] Create weighted selection algorithm
  - [ ] Weight by persona preferences
  - [ ] Weight by trait alignment
  - [ ] Boost chips with good co-occurrence
  - [ ] Test selection diversity and quality

- [ ] **I1.3**: Add chip constraint system [P3]
  - [ ] Implement "avoid" constraints (conflicting chips)
  - [ ] Implement "prefer" constraints (complementary chips)
  - [ ] Add constraint validation
  - [ ] Test constraint enforcement

#### I2. Advanced randomization
- [ ] **I2.1**: Implement constrained randomization [P2]
  - [ ] Add variety enforcement (no repeat chips within N items)
  - [ ] Implement diversity requirements
  - [ ] Add constraint satisfaction for chip selection
  - [ ] Test randomization quality

- [ ] **I2.2**: Add Markov chain selection [P3]
  - [ ] Model chip type transitions (adjective → noun → verb)
  - [ ] Generate sequences with natural flow
  - [ ] Test sequence naturalness
  - [ ] Document Markov chain approach

- [ ] **I2.3**: Content freshness mechanism [P2]
  - [ ] Add timestamp-based regeneration triggers
  - [ ] Implement content versioning
  - [ ] Add freshness indicators
  - [ ] Test regeneration cycles

---

### 🔴 PHASE 11: Code Quality (P2)

**Estimated Time**: 8-10 hours  
**Dependencies**: None (can run in parallel)

#### E1. Code quality enhancements
- [ ] **E1.1**: Refactor description generation for better modularity [P2]
  - [ ] Extract common patterns into reusable functions
  - [ ] Improve function signatures for clarity
  - [ ] Add type hints where missing
  - [ ] Improve docstrings
  - [ ] Add docstrings to all public functions with examples
  - [ ] Add module-level `__init__.py` docstrings explaining each package's purpose
  - [ ] Document complex algorithms
  - [ ] Add inline comments for non-obvious logic

- [ ] **E1.2**: Add logging for config usage [P2]
  - [ ] Log when configs are loaded
  - [ ] Log when fallbacks are used
  - [ ] Add debug logging for config selection
  - [ ] Document logging levels

- [ ] **E1.3**: Code organization improvements [P2]
  - [ ] Extract magic numbers to constants (create `src/constants.py`)
  - [ ] Add type aliases for common types (`ShopDict`, `ConfigDict`, etc.)
  - [ ] Create `src/utils/` directory for shared utilities
  - [ ] Move shared utilities to utils module
  - [ ] Organize utilities by purpose
  - [ ] Group related functions into classes or modules
  - [ ] Document utility functions

- [ ] **E1.4**: Template tooling [P2]
  - [ ] Create `scripts/lint_templates.py` for template validation
  - [ ] Check for missing variables in templates
  - [ ] Check for unused variables in templates
  - [ ] Validate template syntax
  - [ ] Check for common template errors
  - [ ] Add template linting to pre-commit hooks
  - [ ] Create `scripts/preview_template.py` for template preview
  - [ ] Preview template with sample context
  - [ ] Show rendered output
  - [ ] Highlight template variables
  - [ ] Create script to extract template variables
  - [ ] Generate documentation from templates
  - [ ] List all available variables per template

---

### 🟢 PHASE 12: Persona Language Enhancement (P2)

**Estimated Time**: 4-6 hours  
**Dependencies**: Phase 4 complete (A1.1, A1.2)

#### A1. Implement persona language preferences in generation
- [ ] **A1.3**: Create persona language preference weighting system [P2]
  - [ ] Define weighting algorithm for persona preferences
  - [ ] Implement preference scoring for component selection
  - [ ] Add tests for persona preference application
  - [ ] Document persona language selection logic

---

### 🔵 PHASE 13: Analytics & Performance (P2-P3)

**Estimated Time**: 6-8 hours  
**Dependencies**: None (optional enhancements)

#### J1. Basic analytics integration
- [ ] **J1.1**: Add Google Analytics/Search Console setup [P2]
  - [ ] Create analytics configuration
  - [ ] Add tracking code to templates
  - [ ] Set up event tracking for key actions
  - [ ] Document analytics setup

- [ ] **J1.2**: Content performance tracking [P2]
  - [ ] Track which personas/keywords perform best
  - [ ] Monitor page views, time on page
  - [ ] Add conversion tracking (if applicable)
  - [ ] Create performance dashboard

- [ ] **J1.3**: SEO monitoring [P2]
  - [ ] Track keyword rankings (if possible)
  - [ ] Monitor search impressions and clicks
  - [ ] Track structured data validation
  - [ ] Create SEO reporting

#### J2. Performance optimization
- [ ] **J2.1**: Page load optimization [P3]
  - [ ] Optimize CSS delivery
  - [ ] Add image optimization (if images added)
  - [ ] Implement lazy loading for content
  - [ ] Test page speed scores

- [ ] **J2.2**: Content caching strategy [P3]
  - [ ] Implement static site caching
  - [ ] Add cache headers
  - [ ] Optimize regeneration cycles
  - [ ] Test cache effectiveness

---

### 🟣 PHASE 14: Future Enhancements (P3 - OPTIONAL)

**Estimated Time**: Variable  
**Dependencies**: None (future work)

#### F1. Advanced features
- [ ] **F1.1**: Multi-language support [P3]
  - [ ] Design multi-language config structure
  - [ ] Add language selection to configs
  - [ ] Implement language-aware generation
  - [ ] Add tests for multi-language

- [ ] **F1.2**: Pattern inheritance and composition [P3]
  - [ ] Design pattern inheritance system
  - [ ] Implement pattern composition
  - [ ] Add tests for pattern inheritance
  - [ ] Document pattern inheritance

- [ ] **F1.3**: Config versioning and migration [P3]
  - [ ] Design config versioning scheme
  - [ ] Create migration utilities
  - [ ] Add version validation
  - [ ] Document migration process

---

## Dependency Summary

### Hard Dependencies (Must Complete in Order):
- `G1.3` → **G1.1** (Open Graph needs meta descriptions)
- `A1.3` → **A1.1, A1.2** (weighting system builds on persona language)
- `I1.1, I1.2` → **G3.1** (chip enhancements need SEO chips)
- `H1.1` → **G3.1** (FAQs can use SEO chips for keywords)

### Parallel Opportunities:
- **Phase 5** (Developer Experience) can run in parallel with **Phase 6** (SEO Enhancements)
- **Phase 7** (Content Enhancement) can start after Phase 2, but benefits from Phase 6
- **Phase 8** (Documentation) can run in parallel with any implementation phase
- **Phase 9** (Pattern System) is independent
- **Phase 11** (Code Quality) can run in parallel with any phase

### Recommended Execution Order:
1. **Phase 5** (Developer Experience) - Improve workflow immediately
2. **Phase 6** (SEO Enhancements) - Complete SEO foundation
3. **Phase 7** (Content Enhancement) - Add FAQs and content depth
4. **Phase 8** (Documentation) - Document as you go
5. **Phase 9-14** (Enhancements) - Quality improvements and future work

---

## Quick Reference: Task Counts

- **P1 (High Priority)**: 21 remaining tasks
- **P2 (Medium Priority)**: 35 remaining tasks
- **P3 (Low Priority)**: 8 remaining tasks
- **Total Remaining**: 64 tasks

---

**Last Updated**: 2026-01-13  
**Focus**: Complete Phase 5 (Developer Experience) and Phase 6 (SEO Enhancements) for maximum impact
