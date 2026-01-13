# PATCH_TODO_v4.md — "Post-v3 Enhancements & Improvements"

## Status Summary

**Overall Progress**: 0% (0/163 tasks complete)

**Priority Breakdown**:
- ⏸️ P0 (Critical): 0% complete - SEO quick wins identified
- 🔄 P1 (High): 0% complete - Important enhancements pending
- ⏸️ P2 (Medium): 0% complete - Quality improvements pending
- ⏸️ P3 (Low): 0% complete - Optional enhancements and documentation

**Current Status**:
- ✅ v3 implementation complete and production-ready
- 🔄 v4 focuses on enhancements based on v3 audit findings + SWOT analysis
- 📋 Findings prioritized from PATCH_IMPLEMENTATION_AUDIT_v3.md
- 🎯 **NEW**: SEO optimization tasks added based on SWOT analysis (high-impact quick wins)
- 🛠️ **NEW**: Quality of Life improvements integrated (developer experience, tooling, debugging)

---

## Goal (v4)

Address findings from v3 audit and SWOT analysis by:
- Completing persona-aware language selection implementation
- Adding documentation for config-based generation
- Enhancing pattern system capabilities
- Improving developer experience and maintainability
- **NEW**: Implementing SEO optimization (meta tags, structured data, keyword integration)
- **NEW**: Enhancing content generation with semantic keywords and event-driven sequences
- **NEW**: Adding quality of life improvements (workflow tools, better error messages, debugging tools, developer documentation)

## Non-goals (keep for later)
- Remove AI generation entirely (keep as optional)
- Multi-language expansion (EN only maintained)
- Advanced NLP/grammar processing (keep simple templates)
- Performance optimization (not a concern currently)

---

## A) Complete Persona-Aware Language Selection

### A1. Implement persona language preferences in generation

- [ ] A1.1: Enhance shop description generation to use persona language_style [P1]
  - [ ] **MIGRATION**: ✅ Parameter already exists: `persona: Optional[Any] = None` in `generate_shop_descriptions()` (line 120, src/synth/descriptions.py)
  - [ ] Update `generate_shop_descriptions()` to actively use persona.preferred_adjectives when persona provided
  - [ ] **MIGRATION**: Apply persona language only if persona provided (backward compat - already handled)
  - [ ] Weight component selection based on persona preferences
  - [ ] Apply emphasis_phrases in relevant contexts
  - [ ] **MIGRATION**: Update call site: `src/synth/generate.py` line 173 (pass persona from context)
  - [ ] **MIGRATION**: Test backward compatibility (persona=None produces existing output)
  - [ ] Test persona-specific language appears in descriptions

- [ ] A1.2: Add persona-aware menu item description enhancement [P1]
  - [ ] **MIGRATION**: Add `persona: Optional[Persona] = None` parameter to `enhance_menu_item_description()` signature
  - [ ] Integrate persona language_style into menu item descriptions
  - [ ] **MIGRATION**: Apply persona language only if provided (backward compat)
  - [ ] Prefer persona adjectives when generating descriptions
  - [ ] Use persona tone to influence language selection
  - [ ] **MIGRATION**: Update call sites (4 locations in `src/synth/menu_generator.py`):
    - [ ] Line 570: `_generate_common_items_fallback()`
    - [ ] Line 641: `_generate_unique_items_fallback()`
    - [ ] Line 757: `_generate_shop_menu_fallback()` (common items)
    - [ ] Line 846: `_generate_shop_menu_fallback()` (unique items)
  - [ ] **MIGRATION**: Test without persona (existing behavior preserved)
  - [ ] Test different personas produce distinct descriptions

- [ ] A1.3: Create persona language preference weighting system [P2]
  - [ ] Define weighting algorithm for persona preferences
  - [ ] Implement preference scoring for component selection
  - [ ] Add tests for persona preference application
  - [ ] Document persona language selection logic

**Win condition**: Descriptions for different personas use distinct language styles from their language_style configs.

---

## B) Documentation

### B1. Document config structures

- [ ] B1.1: Update docs/CONFIGS.md with phrase_templates.yaml section [P1]
  - [ ] Document spice_levels structure
  - [ ] Document oiliness_levels structure
  - [ ] Document preparation_styles structure
  - [ ] Document menu_item_templates structure
  - [ ] Document persona_tones structure
  - [ ] Include examples for adding new phrases

- [ ] B1.2: Update docs/CONFIGS.md with sentence_patterns.yaml section [P1]
  - [ ] Document placeholder syntax ({{var}}, {{var|filter}})
  - [ ] Document available filters (title, capitalize, lower, upper)
  - [ ] Document pattern structure
  - [ ] Include examples of pattern usage
  - [ ] Document shop_description_patterns and menu_item_patterns

- [ ] B1.3: Update docs/CONFIGS.md with taxonomy descriptive attributes [P1]
  - [ ] Document descriptive_adjectives for proteins/noodles
  - [ ] Document descriptive_phrases for broths
  - [ ] Document preparation_verbs and texture_descriptors
  - [ ] Include examples for adding new descriptive attributes

- [ ] B1.4: Update docs/CONFIGS.md with persona language_style [P1]
  - [ ] Document language_style structure
  - [ ] Explain how persona language affects generation
  - [ ] Include examples for each persona
  - [ ] Document preferred_adjectives, emphasis_phrases, and tone fields

- [ ] B1.5: Document template context structure [P1] ⭐ NEW
  - [ ] Document all page context variables (existing + new)
  - [ ] Document new SEO context variables (meta_description, structured_data, faqs)
  - [ ] Include examples of template variable usage
  - [ ] Document conditional rendering patterns
  - [ ] Add migration notes for template updates

**Win condition**: docs/CONFIGS.md comprehensively documents all config-based description generation configs.

### B2. Create usage guide

- [ ] B2.1: Create docs/TEMPLATE_GENERATION.md [P1]
  - [ ] Explain config-based vs AI generation
  - [ ] Document how to add new phrases
  - [ ] Document how to create new sentence patterns
  - [ ] Document persona-aware language customization
  - [ ] Include examples and best practices
  - [ ] Add troubleshooting section

- [ ] B2.2: Update docs/STAGES.md if needed [P2]
  - [ ] Note config expansion in relevant stages
  - [ ] Update win conditions if changed
  - [ ] Add config validation step to stages
  - [ ] Document config-based generation in stage descriptions

- [ ] B2.3: Create docs/DEVELOPER_GUIDE.md [P1]
  - [ ] Document common workflows
  - [ ] Explain how to add new configs
  - [ ] Document debugging tips
  - [ ] Include architecture overview
  - [ ] Add troubleshooting section
  - [ ] Document all available tools and scripts
  - [ ] Include code examples
  - [ ] Document Makefile commands
  - [ ] Document dev script usage

- [ ] B2.4: Create docs/TROUBLESHOOTING.md [P1]
  - [ ] Document common errors and solutions
  - [ ] Add FAQ section
  - [ ] Include error message explanations
  - [ ] Add "How to report bugs" section
  - [ ] Document known issues and workarounds

- [ ] B2.5: Create docs/ARCHITECTURE.md [P2]
  - [ ] Document data flow diagram
  - [ ] Explain component relationships
  - [ ] Document key design decisions
  - [ ] Show module dependencies
  - [ ] Include sequence diagrams for key flows

- [ ] B2.6: Create config examples [P1]
  - [ ] Create `configs/examples/` directory
  - [ ] Add example configs for common use cases
  - [ ] Add commented examples showing best practices
  - [ ] Add minimal working examples
  - [ ] Link examples in documentation

**Win condition**: Documentation explains how to customize phrase templates and sentence patterns without code changes, and developers have comprehensive guides for all workflows.

---

## C) Enhance Pattern System

### C1. Advanced placeholder features

- [ ] C1.1: Add more placeholder filters [P2]
  - [ ] Add pluralize filter ({{noun|pluralize}})
  - [ ] Add singularize filter
  - [ ] Add uppercase_first filter
  - [ ] Add truncate filter ({{text|truncate:20}})
  - [ ] Update placeholder substitution function
  - [ ] Add tests for new filters

- [ ] C1.2: Add conditional pattern support [P3]
  - [ ] Research conditional pattern syntax (e.g., {{if var}}...{{endif}})
  - [ ] Implement conditional pattern parser
  - [ ] Add tests for conditional patterns
  - [ ] Document conditional pattern usage

- [ ] C1.3: Add pattern validation for referenced variables [P2]
  - [ ] Check referenced variables exist in context
  - [ ] Provide clear error messages for missing variables
  - [ ] Add validation to CLI tool
  - [ ] Add tests for variable validation

**Win condition**: Pattern system supports more filters and provides better validation.

---

## D) Developer Experience

### D1. Improve validation and error messages

- [ ] D1.1: Enhance CLI validation error messages [P1]
  - [ ] Add more detailed error reporting
  - [ ] Include YAML line numbers in config error messages
  - [ ] Show file path and line number for each error
  - [ ] Add "Did you mean...?" suggestions for typos in config keys
  - [ ] Show context around errors (surrounding lines)
  - [ ] Add suggestions for fixing common errors
  - [ ] Improve warning messages
  - [ ] Color-code errors vs warnings (use rich or colorama)

- [ ] D1.2: Improve quality gate error messages [P1]
  - [ ] Show specific examples of what failed (e.g., "Keyword 'noodles' appears 15 times in page X")
  - [ ] Add actionable suggestions (e.g., "Reduce keyword usage by 30%")
  - [ ] Show diff/preview of suggested fixes
  - [ ] Group related errors together
  - [ ] Add severity levels (critical, warning, info)

- [ ] D1.3: Add config validation CLI tool [P1]
  - [ ] Create `scripts/validate_configs.py` standalone tool
  - [ ] Validate all configs at once
  - [ ] Show which configs reference each other
  - [ ] Check for unused config keys (with `--strict` flag)
  - [ ] Validate cross-config consistency
  - [ ] Export validation report as JSON
  - [ ] Add `--fix` mode to auto-fix common issues (with confirmation)

- [ ] D1.4: Add config validation to CI/CD [P2]
  - [ ] Create pre-commit hook for config validation
  - [ ] Add config validation to GitHub Actions (if applicable)
  - [ ] Ensure validation runs on config changes
  - [ ] Document CI/CD integration

- [ ] D1.5: Add config schema documentation [P2]
  - [ ] Generate schema docs from Pydantic models
  - [ ] Include JSON schema export
  - [ ] Add schema validation examples
  - [ ] Document schema structure

- [ ] D1.6: Add custom exception classes [P2]
  - [ ] Create `src/exceptions.py` with custom exceptions
  - [ ] Add `ConfigError` with file path and line number
  - [ ] Add `ValidationError` with context and suggestions
  - [ ] Add `TemplateError` with template name and variable info
  - [ ] Add `GenerationError` with generation context
  - [ ] Update error handling to use custom exceptions
  - [ ] Add error recovery suggestions to exceptions

**Win condition**: Developers get clear, actionable feedback when configs are invalid, and validation is integrated into workflows.

### D2. Testing improvements

- [ ] D2.1: Add performance benchmarks [P1] ⬆️ (Upgraded from P3 - needed BEFORE SEO features)
  - [ ] **MIGRATION**: Run baseline benchmarks BEFORE implementing SEO features (Phase 0)
  - [ ] Create benchmark tests for description generation
  - [ ] Compare config-based vs hardcoded performance
  - [ ] **MIGRATION**: Benchmark SEO generation overhead (meta, structured data, FAQs) after Phase 1
  - [ ] Document performance characteristics
  - [ ] Add performance regression tests
  - [ ] Ensure v4 changes don't degrade generation speed (>10% threshold)

- [ ] D2.2: Add pytest configuration [P1]
  - [ ] Create `pytest.ini` or add to `pyproject.toml`
  - [ ] Configure test discovery patterns
  - [ ] Add markers for slow/fast tests (`@pytest.mark.slow`, `@pytest.mark.fast`)
  - [ ] Configure coverage settings
  - [ ] Add test timeout settings
  - [ ] Document pytest usage in docs/DEVELOPER_GUIDE.md

- [ ] D2.3: Add test fixtures [P1]
  - [ ] Create `tests/conftest.py` with common fixtures
  - [ ] Add `shop_fixture` for generating test shops
  - [ ] Add `config_fixture` for loading test configs
  - [ ] Add `persona_fixture` for test personas
  - [ ] Add `template_fixture` for template rendering
  - [ ] Document fixtures in test documentation

- [ ] D2.4: Add test coverage reporting [P1]
  - [ ] Add `pytest-cov` to requirements.txt
  - [ ] Configure coverage in pytest.ini
  - [ ] Add `make test-coverage` command (see D3.1)
  - [ ] Generate HTML coverage reports
  - [ ] Set minimum coverage threshold (e.g., 80%)

- [ ] D2.5: Add config generation examples [P2]
  - [ ] Create example configs for common use cases
  - [ ] Add test fixtures for different config scenarios
  - [ ] Document how to extend configs
  - [ ] Add examples to documentation

**Win condition**: Testing covers edge cases, provides examples for config extension, and has proper infrastructure.

### D3. Developer workflow and tooling

- [ ] D3.1: Create Makefile with common commands [P1]
  - [ ] Add `make test` → run pytest with coverage
  - [ ] Add `make generate` → generate pages (with default args)
  - [ ] Add `make validate` → run validate_project.py
  - [ ] Add `make quality` → run quality gates
  - [ ] Add `make clean` → remove output directories and caches
  - [ ] Add `make install` → setup virtual environment and dependencies
  - [ ] Add `make help` → show all available commands
  - [ ] Document Makefile usage in README.md

- [ ] D3.2: Improve CLI output and formatting [P1]
  - [ ] Add `--verbose` / `-v` flag to all CLI commands
  - [ ] Add `--quiet` / `-q` flag to suppress non-error output
  - [ ] Implement logging levels (DEBUG, INFO, WARNING, ERROR)
  - [ ] Add progress bars for page generation (use tqdm)
  - [ ] Add progress indicators for quality gate checks
  - [ ] Show estimated time remaining for long operations
  - [ ] Add colored terminal output (use rich or colorama)
  - [ ] Color-code errors (red), warnings (yellow), success (green)
  - [ ] Add `--json` output mode for quality gates (machine-readable)
  - [ ] Add `--pretty` flag for formatted JSON output
  - [ ] Format error messages with clear structure
  - [ ] Add summary statistics at end of operations

- [ ] D3.3: Add CLI help examples [P1]
  - [ ] Add usage examples to all command help text
  - [ ] Show common use cases in help output
  - [ ] Add `--examples` flag to show extended examples
  - [ ] Document examples in README.md

- [ ] D3.4: Create dev helper script [P2]
  - [ ] Create `scripts/dev.py` with interactive commands
  - [ ] Add `dev validate-configs` → validate all configs
  - [ ] Add `dev watch-configs` → watch config files and re-validate on change
  - [ ] Add `dev preview-template <template> <context.json>` → preview template rendering
  - [ ] Add `dev inspect-output <page.html>` → analyze generated page
  - [ ] Add `dev compare-runs <old> <new>` → diff outputs between runs
  - [ ] Document dev script in docs/DEVELOPER_GUIDE.md

- [ ] D3.5: Add command aliases [P2]
  - [ ] Add `gen` alias for `generate_pages`
  - [ ] Add `qa` alias for `run_all` (quality gates)
  - [ ] Add `validate` alias for validation commands
  - [ ] Update help text to show aliases

**Win condition**: Developers can run common tasks with simple, memorable commands and get clear feedback.

### D4. Debugging and observability

- [ ] D4.1: Add debug mode [P1]
  - [ ] Add `--debug` flag to all CLI commands
  - [ ] Enable verbose logging (DEBUG level)
  - [ ] Save intermediate state to `debug/` directory
  - [ ] Log all config loads with file paths
  - [ ] Show random seed used for generation
  - [ ] Log all template rendering attempts
  - [ ] Add debug output formatting (structured logs)

- [ ] D4.2: Add logging configuration [P1]
  - [ ] Create `src/logging_config.py` with logging setup
  - [ ] Configure log levels (DEBUG, INFO, WARNING, ERROR)
  - [ ] Add file logging option (`--log-file`)
  - [ ] Format logs with timestamps and context
  - [ ] Add log rotation for file logs
  - [ ] Document logging in DEVELOPER_GUIDE.md

- [ ] D4.3: Add generation statistics [P1]
  - [ ] Track time per page generation
  - [ ] Track config usage frequency
  - [ ] Track template rendering stats
  - [ ] Track persona/keyword distribution
  - [ ] Show statistics summary at end of generation
  - [ ] Export statistics as JSON
  - [ ] Add `--stats` flag to show detailed stats

- [ ] D4.4: Add output inspection tool [P2]
  - [ ] Create `scripts/inspect_output.py`
  - [ ] Analyze generated HTML pages
  - [ ] Show template variables used
  - [ ] Check for missing variables
  - [ ] Validate HTML structure
  - [ ] Show keyword density per page
  - [ ] Export analysis as JSON

- [ ] D4.5: Add comparison tool [P2]
  - [ ] Create `scripts/compare_runs.py`
  - [ ] Compare outputs between two runs
  - [ ] Show diff of generated pages
  - [ ] Highlight changes in content
  - [ ] Compare quality gate results
  - [ ] Export comparison report

**Win condition**: Developers can easily debug issues and understand what's happening during generation.

### D5. Development environment setup

- [ ] D5.1: Add code formatting configuration [P1]
  - [ ] Add `ruff` or `black` to requirements.txt
  - [ ] Create `ruff.toml` or `pyproject.toml` with formatting rules
  - [ ] Add `make format` command to format code
  - [ ] Add `make lint` command to check formatting
  - [ ] Document formatting standards in docs/DEVELOPER_GUIDE.md

- [ ] D5.2: Create development setup script [P1]
  - [ ] Create `scripts/setup_dev.sh` (and `.bat` for Windows)
  - [ ] Setup virtual environment
  - [ ] Install dependencies
  - [ ] Install pre-commit hooks
  - [ ] Run initial validation
  - [ ] Show setup completion message
  - [ ] Document setup process in README.md

- [ ] D5.3: Add type checking configuration [P2]
  - [ ] Add `mypy` to requirements.txt (optional)
  - [ ] Create `mypy.ini` with type checking rules
  - [ ] Add `make typecheck` command
  - [ ] Start with gradual adoption (check specific modules)
  - [ ] Document type checking in DEVELOPER_GUIDE.md

- [ ] D5.4: Add parallel test execution [P2]
  - [ ] Add `pytest-xdist` to requirements.txt
  - [ ] Configure parallel execution in pytest.ini
  - [ ] Add `make test-parallel` command
  - [ ] Document parallel testing in DEVELOPER_GUIDE.md
  - [ ] Ensure tests are thread-safe

**Win condition**: New developers can set up environment quickly with consistent tooling.

---

## E) Quality Improvements

### E1. Code quality enhancements

- [ ] E1.1: Refactor description generation for better modularity [P2]
  - [ ] Extract common patterns into reusable functions
  - [ ] Improve function signatures for clarity
  - [ ] Add type hints where missing
  - [ ] Improve docstrings
  - [ ] Add docstrings to all public functions with examples
  - [ ] Add module-level `__init__.py` docstrings explaining each package's purpose
  - [ ] Document complex algorithms
  - [ ] Add inline comments for non-obvious logic

- [ ] E1.2: Add logging for config usage [P2]
  - [ ] Log when configs are loaded
  - [ ] Log when fallbacks are used
  - [ ] Add debug logging for config selection
  - [ ] Document logging levels

- [ ] E1.3: Code organization improvements [P2]
  - [ ] Extract magic numbers to constants (create `src/constants.py`)
  - [ ] Add type aliases for common types (`ShopDict`, `ConfigDict`, etc.)
  - [ ] Create `src/utils/` directory for shared utilities
  - [ ] Move shared utilities to utils module
  - [ ] Organize utilities by purpose
  - [ ] Group related functions into classes or modules
  - [ ] Document utility functions

- [ ] E1.4: Template tooling [P2]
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

**Win condition**: Code is more maintainable, errors are clearer, debugging is easier, and templates are validated.

---

## G) SEO Optimization (High Impact - Quick Wins)

### G1. Meta tags and descriptions

- [ ] G1.1: Generate unique meta descriptions per page [P0]
  - [ ] Create `src/seo/meta_generator.py` for meta description generation
  - [ ] Generate keyword-rich meta descriptions (150-160 chars)
  - [ ] Include primary keyword naturally in description
  - [ ] Add persona-specific language to descriptions
  - [ ] **MIGRATION**: Add optional integration with try/except fallback in pipeline
    - [ ] Catch `ImportError` if meta_generator module missing
    - [ ] Catch `ValueError` if generation fails
    - [ ] Fallback to `page.title` or empty string
    - [ ] Log warnings on fallback (use logging module)
  - [ ] **MIGRATION**: Update template with conditional `{% if page.meta_description %}`
  - [ ] **MIGRATION**: Test backward compatibility (pages render without meta_generator)
  - [ ] Integrate into `templates/base/layout.html`
  - [ ] **VALIDATION**: Test uniqueness across pages
    - [ ] Add similarity check (use simhash or shingle comparison)
    - [ ] Ensure <5% duplicate meta descriptions across 200+ pages
    - [ ] Add uniqueness validation to quality gates

- [ ] G1.2: Optimize title tags [P1]
  - [ ] Enhance title generation with keyword optimization
  - [ ] Add city/location to titles where relevant
  - [ ] Ensure titles are compelling and click-worthy
  - [ ] Limit title length to 60 characters
  - [ ] Test title uniqueness and keyword presence

- [ ] G1.3: Add Open Graph tags [P1] ⚠️ **DEPENDS ON G1.1** (must complete G1.1 first)
  - [ ] **MIGRATION**: Depends on G1.1 (use meta_description for og:description)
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

**Win condition**: All pages have unique, keyword-rich meta descriptions and Open Graph tags for social sharing.

### G2. Structured data (JSON-LD)

- [ ] G2.1: Implement LocalBusiness schema [P0]
  - [ ] Create `src/seo/structured_data.py` for schema generation
  - [ ] Generate JSON-LD for shop detail pages
  - [ ] Include name, address (area), price range, cuisine type
  - [ ] Add aggregateRating if reviews exist
  - [ ] **CRITICAL**: Add synthetic data indicator to schema
    - [ ] Add `"demo": true` or `"@type": "DemoLocalBusiness"` property
    - [ ] Include note in description: "Synthetic/demo content for testing"
    - [ ] Document that structured data is for testing only
  - [ ] **MIGRATION**: Add structured_data as optional field in shop context
  - [ ] **MIGRATION**: Update template with conditional `{% if shop.structured_data %}`
  - [ ] **MIGRATION**: Add try/except fallback in pipeline
    - [ ] Catch `ImportError` if structured_data module missing
    - [ ] Catch `ValueError` if schema generation fails
    - [ ] Fallback to None (template renders without schema)
    - [ ] Log warnings on fallback
  - [ ] **MIGRATION**: Test pages render without structured_data
  - [ ] Integrate into shop detail template
  - [ ] **VALIDATION**: Validate with Google Rich Results Test
    - [ ] Test schema syntax (JSON-LD valid)
    - [ ] Note: May show warnings for synthetic data (expected)

- [ ] G2.2: Implement Restaurant/FoodEstablishment schema [P1]
  - [ ] Add Restaurant schema to shop pages
  - [ ] Include menu items, signature dishes
  - [ ] Add servesCuisine, priceRange properties
  - [ ] Link to menu items with MenuItem schema
  - [ ] Test schema validation

- [ ] G2.3: Add BreadcrumbList schema [P1]
  - [ ] Generate breadcrumb schema for all pages
  - [ ] Include home → persona → keyword → shop hierarchy
  - [ ] Integrate into layout template
  - [ ] Test breadcrumb display in search results

**Win condition**: All shop pages have valid LocalBusiness/Restaurant structured data, validated by Google.

### G3. Keyword integration and semantic expansion

- [ ] G3.1: Create SEO chip system [P1]
  - [ ] Create `configs/seo_chips.yaml` with keyword variants
  - [ ] **MIGRATION**: Add version field to config (version: "1.0")
    - [ ] Document versioning strategy (semantic versioning)
    - [ ] Add version validation in loader
  - [ ] Define primary keywords, synonyms, semantic terms
  - [ ] Add long-tail keyword patterns
  - [ ] **MIGRATION**: Create loader with graceful fallback (returns None if missing)
    - [ ] Use `src/config/description_loaders.py` pattern
    - [ ] Catch `FileNotFoundError` → return None
    - [ ] Catch `yaml.YAMLError` → log error, return None
    - [ ] Log info when config loaded successfully
  - [ ] **MIGRATION**: Add validation before use
    - [ ] Validate version field exists
    - [ ] Validate required sections exist
    - [ ] Validate arrays are non-empty
  - [ ] **MIGRATION**: Test generation works without seo_chips.yaml
  - [ ] Create chip selection system with persona weighting
  - [ ] Integrate chips into content generation

- [ ] G3.2: Natural keyword weaving [P1]
  - [ ] Create `src/seo/keyword_weaver.py` module
  - [ ] **MIGRATION**: Add feature flag `USE_KEYWORD_WEAVING` (default: true)
    - [ ] Add to `configs/site.yaml`: `seo: { use_keyword_weaving: true }`
    - [ ] Load flag in pipeline: `site_cfg.get("seo", {}).get("use_keyword_weaving", True)`
    - [ ] Check flag before applying keyword weaving
    - [ ] Document flag in site.yaml comments
  - [ ] Update description generation to include keywords naturally
  - [ ] Add semantic keyword variants to content
  - [ ] **MIGRATION**: Integrate with try/except fallback
    - [ ] Catch `ImportError` if keyword_weaver module missing
    - [ ] Catch `ValueError` if weaving fails
    - [ ] Fallback to original description (no weaving applied)
    - [ ] Log warnings on fallback
  - [ ] Ensure keyword density stays under 2% threshold
    - [ ] Add keyword density calculation
    - [ ] Validate density in quality gates
    - [ ] Fail generation if density exceeds 2%
  - [ ] **MIGRATION**: Test backward compatibility (weaving disabled via flag)
  - [ ] Test keyword integration doesn't affect readability
  - [ ] Add keyword presence validation

- [ ] G3.3: Semantic keyword expansion [P2]
  - [ ] Create semantic keyword mapping (LSI keywords)
  - [ ] Add related terms to content generation
  - [ ] Include contextually relevant synonyms
  - [ ] Test semantic keyword integration
  - [ ] Document semantic keyword strategy

**Win condition**: Keywords are naturally integrated into content with semantic variants, maintaining readability.

---

## H) Content Enhancement

### H1. FAQ sections and related content

- [ ] H1.1: Generate FAQ sections [P1]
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

- [ ] H1.2: Add related terms sections [P2]
  - [ ] Generate "Related Terms" or "You Might Also Like" sections
  - [ ] Link to semantically related keywords
  - [ ] Include internal links with keyword-rich anchor text
  - [ ] Test related content relevance

- [ ] H1.3: Content expansion for depth [P2]
  - [ ] Expand shop descriptions with more detail
  - [ ] Add "Why This Fits" expanded explanations
  - [ ] Include tips and recommendations sections
  - [ ] Test content depth and value

**Win condition**: Pages include FAQ sections with schema markup and expanded, valuable content.

### H2. Event-driven content sequences

- [ ] H2.1: Implement content sequence generator [P2]
  - [ ] Create `src/seo/content_sequences.py`
  - [ ] Define event types (opening, context, features, details, conclusion)
  - [ ] Generate content as narrative flow
  - [ ] Integrate keywords into each event
  - [ ] Test sequence naturalness and flow

- [ ] H2.2: Add sequence patterns to configs [P2]
  - [ ] Create `configs/content_sequences.yaml`
  - [ ] **MIGRATION**: Add version field to config (version: "1.0") for consistency
  - [ ] Define sequence templates per persona
  - [ ] Add event-specific chip selection rules
  - [ ] Test different sequence variations

- [ ] H2.3: Persona-aware sequences [P2]
  - [ ] Customize sequences by persona
  - [ ] Apply persona language style to sequences
  - [ ] Test persona-specific sequence quality

**Win condition**: Content is generated as natural narrative sequences with keyword integration.

---

## I) Advanced Chip System

### I1. Multi-dimensional chips

- [ ] I1.1: Enhance chip system with metadata [P2]
  - [ ] Add intensity, persona_weights, semantic_tags to chips
  - [ ] Create co-occurrence rules (avoid/prefer relationships)
  - [ ] Update chip selection to use metadata
  - [ ] Test chip selection with weights

- [ ] I1.2: Implement weighted chip selection [P2]
  - [ ] Create weighted selection algorithm
  - [ ] Weight by persona preferences
  - [ ] Weight by trait alignment
  - [ ] Boost chips with good co-occurrence
  - [ ] Test selection diversity and quality

- [ ] I1.3: Add chip constraint system [P3]
  - [ ] Implement "avoid" constraints (conflicting chips)
  - [ ] Implement "prefer" constraints (complementary chips)
  - [ ] Add constraint validation
  - [ ] Test constraint enforcement

**Win condition**: Chip system uses multi-dimensional metadata for intelligent, persona-aware selection.

### I2. Advanced randomization

- [ ] I2.1: Implement constrained randomization [P2]
  - [ ] Add variety enforcement (no repeat chips within N items)
  - [ ] Implement diversity requirements
  - [ ] Add constraint satisfaction for chip selection
  - [ ] Test randomization quality

- [ ] I2.2: Add Markov chain selection [P3]
  - [ ] Model chip type transitions (adjective → noun → verb)
  - [ ] Generate sequences with natural flow
  - [ ] Test sequence naturalness
  - [ ] Document Markov chain approach

- [ ] I2.3: Content freshness mechanism [P2]
  - [ ] Add timestamp-based regeneration triggers
  - [ ] Implement content versioning
  - [ ] Add freshness indicators
  - [ ] Test regeneration cycles

**Win condition**: Randomization ensures variety and natural flow while maintaining quality.

---

## J) Analytics & Performance

### J1. Basic analytics integration

- [ ] J1.1: Add Google Analytics/Search Console setup [P2]
  - [ ] Create analytics configuration
  - [ ] Add tracking code to templates
  - [ ] Set up event tracking for key actions
  - [ ] Document analytics setup

- [ ] J1.2: Content performance tracking [P2]
  - [ ] Track which personas/keywords perform best
  - [ ] Monitor page views, time on page
  - [ ] Add conversion tracking (if applicable)
  - [ ] Create performance dashboard

- [ ] J1.3: SEO monitoring [P2]
  - [ ] Track keyword rankings (if possible)
  - [ ] Monitor search impressions and clicks
  - [ ] Track structured data validation
  - [ ] Create SEO reporting

**Win condition**: Analytics provide insights into content performance and SEO effectiveness.

### J2. Performance optimization

- [ ] J2.1: Page load optimization [P3]
  - [ ] Optimize CSS delivery
  - [ ] Add image optimization (if images added)
  - [ ] Implement lazy loading for content
  - [ ] Test page speed scores

- [ ] J2.2: Content caching strategy [P3]
  - [ ] Implement static site caching
  - [ ] Add cache headers
  - [ ] Optimize regeneration cycles
  - [ ] Test cache effectiveness

**Win condition**: Pages load quickly and efficiently.

---

## F) Future Enhancements (P3 - Optional)

### F1. Advanced features

- [ ] F1.1: Multi-language support [P3]
  - [ ] Design multi-language config structure
  - [ ] Add language selection to configs
  - [ ] Implement language-aware generation
  - [ ] Add tests for multi-language

- [ ] F1.2: Pattern inheritance and composition [P3]
  - [ ] Design pattern inheritance system
  - [ ] Implement pattern composition
  - [ ] Add tests for pattern inheritance
  - [ ] Document pattern inheritance

- [ ] F1.3: Config versioning and migration [P3]
  - [ ] Design config versioning scheme
  - [ ] Create migration utilities
  - [ ] Add version validation
  - [ ] Document migration process

**Win condition**: System supports advanced features for future expansion.

---

## Implementation Order (Recommended)

### Immediate (Next 30 Days) - SEO Quick Wins + QoL Foundation
1. **Phase 1 - SEO Foundation (P0-P1)**: G1.1, G2.1, G1.2 - Meta tags, structured data
2. **Phase 2 - Keyword Integration (P1)**: G3.1, G3.2 - Natural keyword weaving
3. **Phase 1-QoL - Developer Workflow (P1)**: D3.1, D3.2, D1.1, D1.2 - Makefile, CLI improvements, error messages (can run in parallel with SEO)

### Short-term (Next 90 Days) - Content Enhancement + QoL Tools
4. **Phase 3 - Documentation (P1)**: B1.1-B1.4, B2.1, B2.3, B2.4 - Essential docs + developer guide
5. **Phase 4 - Persona Language (P1)**: A1.1-A1.2 - Complete v3 infrastructure
6. **Phase 5 - Content Depth (P1)**: H1.1, H1.2 - FAQ sections, related content
7. **Phase 2-QoL - Testing & Debugging (P1)**: D2.2-D2.4, D4.1-D4.3, D5.1-D5.2 - Test infrastructure, debug mode, logging (can run in parallel)

### Medium-term (Next 6 Months) - Advanced Features + QoL Polish
8. **Phase 6 - Developer Experience (P1-P2)**: D1.3-D1.6, D3.3-D3.5 - Config validation, dev scripts, custom exceptions
9. **Phase 7 - Content Sequences (P2)**: H2.1, H2.2 - Event-driven generation
10. **Phase 8 - Chip System (P2)**: I1.1, I1.2 - Multi-dimensional chips
11. **Phase 9 - Pattern Enhancements (P2)**: C1.1, C1.3 - Extend capabilities
12. **Phase 10 - Quality Improvements (P2)**: E1.1-E1.4 - Polish, code organization, template tooling
13. **Phase 3-QoL - Advanced QoL (P2)**: D4.4-D4.5, D5.3-D5.4 - Inspection tools, parallel tests, type checking

### Long-term (6-12 Months) - Optimization
14. **Phase 11 - Analytics (P2)**: J1.1, J1.2 - Performance tracking
15. **Phase 12 - Advanced Features (P3)**: F1.1-F1.3, I2.2 - Future expansion

---

## Quick "v4 Definition of Done"

### Core v4 Goals
- [ ] Persona-aware language selection fully implemented
- [ ] All configs documented in docs/CONFIGS.md
- [ ] Usage guide created (docs/TEMPLATE_GENERATION.md)
- [ ] CLI validation error messages improved
- [ ] Pattern system supports additional filters
- [ ] Developer experience improvements complete
- [ ] Code quality enhanced (logging, error handling, modularity)

### SEO Goals (NEW - High Priority)
- [ ] Meta descriptions generated for all pages
- [ ] Structured data (JSON-LD) implemented and validated
- [ ] Open Graph tags added for social sharing
- [ ] Keywords naturally integrated into content
- [ ] FAQ sections with schema markup added
- [ ] Title tags optimized and keyword-rich

### Content Enhancement Goals (NEW)
- [ ] Event-driven content sequences implemented
- [ ] SEO chip system with semantic keywords
- [ ] Content depth improved with expanded descriptions
- [ ] Related terms and internal linking enhanced

### Quality of Life Goals (NEW)
- [ ] Makefile with common commands available
- [ ] Enhanced error messages with line numbers and suggestions
- [ ] Progress indicators for long operations
- [ ] Colored terminal output for better readability
- [ ] Debug mode with verbose logging
- [ ] Developer guide and troubleshooting documentation
- [ ] Pre-commit hooks for validation
- [ ] Test fixtures and configuration
- [ ] Config validation CLI tool
- [ ] Generation statistics and observability

---

## Pre-Migration Prerequisites

### PR1. Validate v3 completion [P0]
- [ ] PR1.1: Verify v3 patch is complete and production-ready
  - [ ] Check PATCH_TODO_v3.md shows 100% P0/P1 completion
  - [ ] Run full test suite and verify all tests pass
  - [ ] Generate baseline site output for comparison
  - [ ] Document current template context structure
  - [ ] Run quality gates and record baseline metrics
- [ ] PR1.2: Create migration branch
  - [ ] Create feature branch: `patch/v4-seo-enhancements`
  - [ ] Ensure clean working directory
  - [ ] Tag current state as baseline

**Win condition**: v3 verified complete, baseline established, ready for v4 migration.

---

## Critical Path (Minimum Viable Enhancement)

**Goal**: Address most important findings from v3 audit + SEO quick wins from SWOT analysis.

### Phase 0: Prerequisites (CRITICAL - Must Complete First)
- [ ] **PR1.1**: Verify v3 completion and create baseline
- [ ] **PR1.2**: Create migration branch
- [ ] **D2.1-BASELINE**: Run performance benchmarks (establish baseline metrics)

### Phase 1: SEO Foundation (CRITICAL - High Impact Quick Wins)
- [ ] **G1.1**: Generate unique meta descriptions per page
- [ ] **G2.1**: Implement LocalBusiness schema (JSON-LD)
- [ ] **G1.2**: Optimize title tags with keywords
- [ ] **INTEGRATION-TEST-1**: Test full SEO pipeline (meta + structured data + titles)

### Phase 2: Keyword Integration (HIGH - SEO Content)
- [ ] **G3.1**: Create SEO chip system
- [ ] **G3.2**: Natural keyword weaving into content
- [ ] **INTEGRATION-TEST-2**: Test keyword integration with SEO foundation

### Phase 3: Documentation (HIGH - User Enablement)
- [ ] **B1.1-B1.4**: Document all config structures
- [ ] **B2.1**: Create usage guide

### Phase 4: Persona Language (HIGH - Complete v3 Infrastructure)
- [ ] **A1.1**: Implement persona language in shop descriptions
- [ ] **A1.2**: Implement persona language in menu descriptions

### Phase 5: Developer Experience (MEDIUM - Improve Workflow)
- [ ] **D1.1**: Improve CLI validation error messages
- [ ] **D1.3**: Add config validation CLI tool
- [ ] **D3.1**: Create Makefile with common commands
- [ ] **D3.2**: Improve CLI output and formatting

**Critical Path Win Condition**: Prerequisites validated (including baseline benchmarks), SEO foundation complete (meta tags, structured data), keywords integrated, integration tests passing, documentation complete, persona language working, validation integrated into workflows, and basic developer tooling in place.

---

## Notes

- Based on findings from PATCH_IMPLEMENTATION_AUDIT_v3.md + SWOT analysis
- Prioritized by impact and dependencies
- **P0 (Critical)**: SEO quick wins (meta tags, structured data) - High impact, low effort
- **P1 (High)**: Essential enhancements for usability and SEO
- **P2 (Medium)**: Quality improvements, content enhancement, developer experience
- **P3 (Low)**: Future enhancements and advanced features

### Quality of Life Integration

This patch now includes quality of life improvements integrated from PATCH_TODO_QoL.md:
- **Developer Workflow (D3)**: Makefile, CLI improvements, dev scripts
- **Enhanced Error Handling (D1)**: Better error messages, config validation tools, custom exceptions
- **Testing Infrastructure (D2)**: Pytest configuration, fixtures, coverage reporting
- **Debugging Tools (D4)**: Debug mode, logging, statistics, inspection tools
- **Development Environment (D5)**: Code formatting, setup scripts, type checking
- **Documentation (B2.3-B2.5)**: Developer guide, troubleshooting, architecture docs
- **Code Quality (E1)**: Code organization, template tooling

**QoL items can be implemented in parallel with SEO work** - they don't block each other and actually help with v4 development. Priority QoL items (D3.1, D3.2, D1.1, D1.2) are recommended for Phase 1-QoL to improve productivity immediately.

### SWOT Analysis Integration

This v4 plan incorporates findings from SWOT analysis:
- **Strengths leveraged**: Config-based system, persona targeting, quality gates
- **Weaknesses addressed**: SEO gaps (meta tags, structured data), keyword integration
- **Opportunities pursued**: SEO optimization, content enhancement, semantic keywords
- **Threats mitigated**: Algorithm updates (E-E-A-T focus), content quality improvements

### Priority Rationale

**P0 (SEO Quick Wins)**: Meta descriptions and structured data are high-impact, low-effort improvements that directly address SEO weaknesses identified in SWOT analysis. These can be implemented quickly and provide immediate SEO benefits.

**P1 (High Priority)**: Keyword integration, FAQ sections, and persona language completion are essential for both SEO and content quality. These build on existing infrastructure.

**P2 (Medium Priority)**: Content sequences, chip system enhancements, and developer experience improvements enhance the system but aren't blocking for SEO goals.

**P3 (Low Priority)**: Advanced features like multi-language and pattern inheritance are future enhancements that can wait until core SEO and content goals are met.

---

## Migration-Critical Path Analysis

### Migration Strategy Overview

**Principle**: All v4 enhancements must be **additive and optional** to maintain backward compatibility.

**Key Migration Patterns Applied**:
1. **Optional Integration**: New modules integrated with try/except fallbacks
2. **Feature Flags**: Use environment variables or config flags for gradual rollout
3. **Template Conditionals**: All new template variables wrapped in `{% if %}` blocks
4. **Optional Parameters**: New function parameters default to None/empty
5. **Config Versioning**: New configs include version field for future migration

### Migration Tasks by Phase

#### Phase 1: SEO Foundation (G1.1, G2.1, G1.2)
- ✅ **G1.1 Migration**: Optional meta description generation with fallback to title
- ✅ **G2.1 Migration**: Optional structured_data field, conditional template rendering
- ✅ **G1.2 Migration**: Backward-compatible title enhancement (preserves existing behavior)

**Migration Risk**: **LOW** - All changes are additive, existing functionality preserved

#### Phase 2: Keyword Integration (G3.1, G3.2)
- ✅ **G3.1 Migration**: Config loader with graceful fallback, version field
- ✅ **G3.2 Migration**: Feature flag controlled, try/except integration

**Migration Risk**: **MEDIUM** - New config file, but optional with fallback

#### Phase 3: Persona Language (A1.1, A1.2)
- ✅ **A1.1 Migration**: Optional persona parameter, backward compatible
- ✅ **A1.2 Migration**: Optional persona parameter, existing behavior preserved

**Migration Risk**: **LOW** - Function signature changes are backward compatible

#### Phase 4: Content Enhancement (H1.1)
- ✅ **H1.1 Migration**: Optional FAQs in page context, conditional rendering

**Migration Risk**: **LOW** - Additive feature, doesn't affect existing content

### Migration Testing Requirements

**Pre-Migration Baseline**:
- [ ] Generate current site (baseline output)
- [ ] Run quality gates (baseline metrics)
- [ ] Document current template context structure

**During Migration**:
- [ ] Test each phase independently
- [ ] Verify backward compatibility (old code path works)
- [ ] Test graceful fallbacks (missing configs, failed generation)
- [ ] Validate new features (meta tags, structured data, FAQs)

**Post-Migration**:
- [ ] Compare output before/after (no regressions)
- [ ] Run quality gates (should pass or improve)
- [ ] Validate SEO elements (Google Rich Results Test)
- [ ] Performance check (no degradation)

### Rollback Strategy

Each phase can be rolled back independently:

**Phase 1 Rollback**:
- Remove meta_generator.py import → falls back to title
- Remove structured_data generation → template renders without schema
- Revert title optimization → original behavior restored

**Phase 2 Rollback**:
- Remove seo_chips.yaml → generation works without it
- Set `USE_KEYWORD_WEAVING=false` → original descriptions used

**Phase 3 Rollback**:
- Set `persona=None` in all calls → existing behavior restored

**Phase 4 Rollback**:
- Remove FAQ generation → template renders without FAQ section

---

## Patch Sanity Evaluation

### ✅ Strengths

1. **Clear Prioritization**: P0/P1/P2/P3 breakdown is logical and actionable
2. **Dependencies Identified**: Critical path shows clear phase dependencies
3. **Migration-Aware**: Migration tasks now injected into each section
4. **Backward Compatibility**: All changes designed to be optional/additive
5. **Testing Strategy**: Quality gates and validation included
6. **Documentation**: Documentation tasks included (B1, B2)

### ⚠️ Potential Issues

1. **Missing Prerequisites Check**:
   - **Issue**: No explicit check that v3 is complete before starting v4
   - **Fix**: Add prerequisite validation task

2. **Config Validation Missing**:
   - **Issue**: New configs (seo_chips.yaml) need validation but not explicitly in G3.1
   - **Fix**: Already addressed in migration tasks ✅

3. **Template Context Expansion**:
   - **Issue**: Multiple new template variables (meta_description, structured_data, faqs) - need to document context structure
   - **Fix**: Add documentation task for template context

4. **Performance Impact**:
   - **Issue**: No explicit performance testing for SEO generation overhead
   - **Fix**: Add performance benchmark task

5. **SEO Validation Timing**:
   - **Issue**: Google Rich Results Test validation should be continuous, not just at end
   - **Fix**: Add validation to each structured data task

### 🔍 Dependency Analysis

**Correct Dependencies**:
- ✅ G3.2 depends on G3.1 (keyword weaving needs SEO chips)
- ✅ A1.1 and A1.2 are independent (can be done in parallel)
- ✅ Phase 1 (SEO Foundation) is independent

**Missing Dependencies**:
- ⚠️ H1.1 (FAQs) could benefit from G3.1 (SEO chips) for keyword-rich Q&A
- ⚠️ G1.3 (Open Graph) should depend on G1.1 (meta descriptions) for og:description

### 📊 Task Count Analysis

- **Total Tasks**: 163 tasks (95 original + 68 QoL)
- **P0 (Critical)**: 2 tasks (G1.1, G2.1) - ✅ Reasonable
- **P1 (High)**: ~45 tasks (25 original + 20 QoL) - ✅ Manageable
- **P2 (Medium)**: ~80 tasks (40 original + 40 QoL) - ✅ Appropriate for enhancements
- **P3 (Low)**: ~36 tasks (28 original + 8 QoL) - ✅ Future work

**Assessment**: Task distribution is reasonable. QoL tasks can be done in parallel with SEO work, so effective workload is manageable. Many QoL tasks are quick wins that improve productivity.

### 🎯 Critical Path Sanity

**Phase 1 (SEO Foundation)**: ✅ **SANE**
- G1.1, G2.1, G1.2 are independent and high-impact
- Migration tasks ensure backward compatibility
- Can be done in parallel

**Phase 2 (Keyword Integration)**: ✅ **SANE**
- G3.1 before G3.2 is correct (chips needed for weaving)
- Migration tasks handle config fallback properly

**Phase 3 (Documentation)**: ✅ **SANE**
- Documentation should come after implementation
- But could be done in parallel with Phase 1-2

**Phase 4 (Persona Language)**: ✅ **SANE**
- A1.1 and A1.2 are independent
- Migration tasks ensure backward compatibility

**Phase 5 (Developer Experience)**: ✅ **SANE**
- D1.1, D1.2 are quality improvements
- Appropriate for later phases

### 🚨 Risk Assessment

| Risk | Severity | Mitigation | Status |
|------|----------|------------|--------|
| Breaking existing pipeline | HIGH | Migration tasks with fallbacks | ✅ Mitigated |
| Config file errors | MEDIUM | Validation and graceful fallback | ✅ Mitigated |
| Template rendering errors | MEDIUM | Conditional blocks, default values | ✅ Mitigated |
| Performance degradation | LOW | No explicit benchmarks | ⚠️ Add benchmark task |
| SEO validation failures | MEDIUM | Google Rich Results Test | ✅ Included |
| Missing prerequisites | MEDIUM | No explicit check | ⚠️ Add prerequisite task |

### ✅ Overall Sanity Assessment

**VERDICT**: **PATCH IS SANE** ✅

**Rationale**:
1. ✅ Clear prioritization and dependencies
2. ✅ Migration tasks properly injected
3. ✅ Backward compatibility maintained
4. ✅ Testing strategy included
5. ✅ Rollback strategy defined
6. ⚠️ Minor gaps (prerequisites, performance) but not blocking

**Recommendations**:
1. ✅ Add prerequisite validation task (check v3 completion) - **DONE** (PR1.1)
2. ✅ Add performance benchmark task - **DONE** (D2.1 moved to Phase 0)
3. ✅ Add template context documentation task - **DONE** (B1.5)
4. ✅ Consider moving G1.3 (Open Graph) to depend on G1.1 explicitly - **DONE** (dependency noted)

**Additional Refinements Applied**:
5. ✅ Updated A1.1 to reflect existing persona parameter
6. ✅ Added synthetic data warning to G2.1 structured data
7. ✅ Listed all call sites for A1.1 and A1.2
8. ✅ Specified feature flag implementation details for G3.2
9. ✅ Added integration tests after Phase 1 and Phase 2
10. ✅ Added error handling specifications (try/except patterns)
11. ✅ Added meta description uniqueness validation
12. ✅ Added version field to content_sequences.yaml for consistency

---

**Last Updated**: 2026-01-12  
**Migration Tasks**: ✅ Injected  
**Sanity Evaluation**: ✅ PASSED (with minor recommendations)  
**Refinements Applied**: ✅ All critical issues addressed

---

## Refinement Summary (2026-01-12)

### Critical Fixes Applied

1. **A1.1 Migration Task Updated**
   - ✅ Noted that `persona` parameter already exists in function signature
   - ✅ Updated to focus on implementation rather than adding parameter
   - ✅ Added explicit call site location (`src/synth/generate.py` line 173)

2. **A1.2 Call Sites Documented**
   - ✅ Added all 4 call site locations in `menu_generator.py`
   - ✅ Lines 570, 641, 757, 846 explicitly listed

3. **G2.1 Synthetic Data Warning Added**
   - ✅ Added critical task to include synthetic data indicator in JSON-LD
   - ✅ Prevents misleading search engines with synthetic business data

4. **G3.2 Feature Flag Implementation Specified**
   - ✅ Added implementation details (config location, loading pattern)
   - ✅ Specified default value and flag checking logic
   - ✅ Documented in site.yaml structure

5. **Error Handling Specifications Added**
   - ✅ Added try/except patterns for all migration tasks
   - ✅ Specified error types to catch (ImportError, ValueError)
   - ✅ Defined fallback behaviors for each case
   - ✅ Added logging requirements

6. **Performance Benchmarks Moved Earlier**
   - ✅ D2.1 upgraded to P1 and moved to Phase 0
   - ✅ Baseline benchmarks must run before SEO features
   - ✅ Added 10% degradation threshold

7. **Meta Description Uniqueness Validation**
   - ✅ Added specific validation requirements (simhash/shingle)
   - ✅ Added <5% duplicate threshold
   - ✅ Integrated into quality gates

8. **G1.3 Dependency Enforced**
   - ✅ Added explicit dependency note and warning
   - ✅ Specified image requirements (1200x630px)
   - ✅ Added social sharing validation tools

9. **Integration Tests Added**
   - ✅ Added INTEGRATION-TEST-1 after Phase 1
   - ✅ Added INTEGRATION-TEST-2 after Phase 2
   - ✅ Ensures full pipeline works end-to-end

10. **Config Versioning Consistency**
    - ✅ Added version field to content_sequences.yaml
    - ✅ Documented versioning strategy
    - ✅ All new configs now have version fields

### Migration Pattern Standardization

All migration tasks now follow consistent pattern:
- **Error Handling**: try/except with ImportError, ValueError
- **Fallback Behavior**: Graceful degradation (None, empty list, original value)
- **Logging**: Warnings logged on fallback
- **Testing**: Backward compatibility tests required
- **Template Conditionals**: All new variables wrapped in `{% if %}` blocks

### Quality Improvements

- **Validation**: Added validation requirements for all new features
- **Testing**: Integration tests added at key phases
- **Documentation**: Template context documentation task added (B1.5)
- **Performance**: Baseline benchmarks required before changes

### Remaining Minor Items

- ⚠️ Open Graph image asset creation (documented but needs asset)
- ⚠️ Google Rich Results Test validation (requires internet/API access)
- ⚠️ Social sharing preview testing (requires external tools)

These are non-blocking and can be handled during implementation.
