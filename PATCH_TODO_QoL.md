# PATCH_TODO_QoL.md — "Quality of Life Improvements"

## Status Summary

**Overall Progress**: 0% (0/68 tasks complete)

**Priority Breakdown**:
- ⏸️ P0 (Critical): 0% complete - Quick wins for immediate productivity
- 🔄 P1 (High): 0% complete - Essential developer experience improvements
- ⏸️ P2 (Medium): 0% complete - Nice-to-have enhancements
- ⏸️ P3 (Low): 0% complete - Future polish

**Current Status**:
- 🎯 Focus: Improve developer workflow, error handling, and tooling
- 📋 Based on codebase analysis and common pain points
- 🔄 Can be implemented in parallel with v4 SEO work

---

## Goal (QoL)

Improve developer experience and productivity by:
- Adding common workflow shortcuts (Makefile, scripts)
- Enhancing error messages and validation feedback
- Improving CLI usability and output formatting
- Adding debugging and observability tools
- Creating better documentation and examples
- Streamlining testing and development workflows

## Non-goals (keep for later)
- Major architectural changes
- Performance optimization (unless it blocks development)
- Advanced IDE integrations
- Complex build systems

---

## K) Developer Workflow & Tooling

### K1. Common command shortcuts

- [ ] K1.1: Create Makefile with common commands [P1]
  - [ ] Add `make test` → run pytest with coverage
  - [ ] Add `make generate` → generate pages (with default args)
  - [ ] Add `make validate` → run validate_project.py
  - [ ] Add `make quality` → run quality gates
  - [ ] Add `make clean` → remove output directories and caches
  - [ ] Add `make install` → setup virtual environment and dependencies
  - [ ] Add `make help` → show all available commands
  - [ ] Document Makefile usage in README.md

- [ ] K1.2: Create dev helper script [P2]
  - [ ] Create `scripts/dev.py` with interactive commands
  - [ ] Add `dev validate-configs` → validate all configs
  - [ ] Add `dev watch-configs` → watch config files and re-validate on change
  - [ ] Add `dev preview-template <template> <context.json>` → preview template rendering
  - [ ] Add `dev inspect-output <page.html>` → analyze generated page
  - [ ] Add `dev compare-runs <old> <new>` → diff outputs between runs
  - [ ] Document dev script in docs/DEVELOPER_GUIDE.md

- [ ] K1.3: Add command aliases to CLI [P2]
  - [ ] Add `gen` alias for `generate_pages`
  - [ ] Add `qa` alias for `run_all` (quality gates)
  - [ ] Add `validate` alias for validation commands
  - [ ] Update help text to show aliases

**Win condition**: Developers can run common tasks with simple, memorable commands.

---

### K2. CLI improvements

- [ ] K2.1: Add verbose/quiet flags [P1]
  - [ ] Add `--verbose` / `-v` flag to all CLI commands
  - [ ] Add `--quiet` / `-q` flag to suppress non-error output
  - [ ] Implement logging levels (DEBUG, INFO, WARNING, ERROR)
  - [ ] Use logging module consistently across all commands
  - [ ] Document logging levels in help text

- [ ] K2.2: Add progress indicators [P1]
  - [ ] Add progress bars for page generation (use tqdm)
  - [ ] Add progress indicators for quality gate checks
  - [ ] Show estimated time remaining for long operations
  - [ ] Add `--no-progress` flag to disable progress bars
  - [ ] Ensure progress bars work in CI/non-TTY environments

- [ ] K2.3: Improve output formatting [P1]
  - [ ] Add colored terminal output (use rich or colorama)
  - [ ] Color-code errors (red), warnings (yellow), success (green)
  - [ ] Add `--json` output mode for quality gates (machine-readable)
  - [ ] Add `--pretty` flag for formatted JSON output
  - [ ] Format error messages with clear structure
  - [ ] Add summary statistics at end of operations

- [ ] K2.4: Add interactive mode [P2]
  - [ ] Add `--interactive` / `-i` flag to generation pipeline
  - [ ] Prompt for config file if not provided
  - [ ] Ask for confirmation before overwriting output
  - [ ] Show preview of what will be generated
  - [ ] Allow step-by-step execution with prompts

- [ ] K2.5: Add help examples [P1]
  - [ ] Add usage examples to all command help text
  - [ ] Show common use cases in help output
  - [ ] Add `--examples` flag to show extended examples
  - [ ] Document examples in README.md

**Win condition**: CLI is user-friendly with clear feedback, progress indicators, and helpful examples.

---

### K3. Error handling and validation

- [ ] K3.1: Enhance config error messages [P1]
  - [ ] Include YAML line numbers in config error messages
  - [ ] Show file path and line number for each error
  - [ ] Add "Did you mean...?" suggestions for typos in config keys
  - [ ] Show context around errors (surrounding lines)
  - [ ] Add suggestions for fixing common errors
  - [ ] Color-code errors vs warnings

- [ ] K3.2: Improve quality gate error messages [P1]
  - [ ] Show specific examples of what failed (e.g., "Keyword 'noodles' appears 15 times in page X")
  - [ ] Add actionable suggestions (e.g., "Reduce keyword usage by 30%")
  - [ ] Show diff/preview of suggested fixes
  - [ ] Group related errors together
  - [ ] Add severity levels (critical, warning, info)

- [ ] K3.3: Add config validation CLI tool [P1]
  - [ ] Create `scripts/validate_configs.py` standalone tool
  - [ ] Validate all configs at once
  - [ ] Show which configs reference each other
  - [ ] Check for unused config keys (with `--strict` flag)
  - [ ] Validate cross-config consistency
  - [ ] Export validation report as JSON
  - [ ] Add `--fix` mode to auto-fix common issues (with confirmation)

- [ ] K3.4: Add custom exception classes [P2]
  - [ ] Create `src/exceptions.py` with custom exceptions
  - [ ] Add `ConfigError` with file path and line number
  - [ ] Add `ValidationError` with context and suggestions
  - [ ] Add `TemplateError` with template name and variable info
  - [ ] Add `GenerationError` with generation context
  - [ ] Update error handling to use custom exceptions
  - [ ] Add error recovery suggestions to exceptions

**Win condition**: Errors are clear, actionable, and include context for quick debugging.

---

## L) Testing & Development Tools

### L1. Testing infrastructure

- [ ] L1.1: Add pytest configuration [P1]
  - [ ] Create `pytest.ini` or add to `pyproject.toml`
  - [ ] Configure test discovery patterns
  - [ ] Add markers for slow/fast tests (`@pytest.mark.slow`, `@pytest.mark.fast`)
  - [ ] Configure coverage settings
  - [ ] Add test timeout settings
  - [ ] Document pytest usage in docs/DEVELOPER_GUIDE.md

- [ ] L1.2: Add test fixtures [P1]
  - [ ] Create `tests/conftest.py` with common fixtures
  - [ ] Add `shop_fixture` for generating test shops
  - [ ] Add `config_fixture` for loading test configs
  - [ ] Add `persona_fixture` for test personas
  - [ ] Add `template_fixture` for template rendering
  - [ ] Document fixtures in test documentation

- [ ] L1.3: Add parallel test execution [P2]
  - [ ] Add `pytest-xdist` to requirements.txt
  - [ ] Configure parallel execution in pytest.ini
  - [ ] Add `make test-parallel` command
  - [ ] Document parallel testing in DEVELOPER_GUIDE.md
  - [ ] Ensure tests are thread-safe

- [ ] L1.4: Add test coverage reporting [P1]
  - [ ] Add `pytest-cov` to requirements.txt
  - [ ] Configure coverage in pytest.ini
  - [ ] Add `make test-coverage` command
  - [ ] Generate HTML coverage reports
  - [ ] Add coverage badge to README (if applicable)
  - [ ] Set minimum coverage threshold (e.g., 80%)

- [ ] L1.5: Add test watch mode [P2]
  - [ ] Add `pytest-watch` or `ptw` to requirements.txt
  - [ ] Add `make test-watch` command
  - [ ] Auto-run tests on file changes
  - [ ] Filter tests to only run relevant ones
  - [ ] Document watch mode usage

**Win condition**: Testing is fast, easy, and provides clear feedback.

---

### L2. Development environment

- [ ] L2.1: Add pre-commit hooks [P1]
  - [ ] Create `.pre-commit-config.yaml`
  - [ ] Add config YAML validation hook
  - [ ] Add basic linting (ruff or black formatting check)
  - [ ] Add import sorting check
  - [ ] Add basic type checking (mypy, optional)
  - [ ] Add test runner for changed files only
  - [ ] Document pre-commit setup in README.md

- [ ] L2.2: Add code formatting configuration [P1]
  - [ ] Add `ruff` or `black` to requirements.txt
  - [ ] Create `ruff.toml` or `pyproject.toml` with formatting rules
  - [ ] Add `make format` command to format code
  - [ ] Add `make lint` command to check formatting
  - [ ] Document formatting standards in docs/DEVELOPER_GUIDE.md

- [ ] L2.3: Add type checking configuration [P2]
  - [ ] Add `mypy` to requirements.txt (optional)
  - [ ] Create `mypy.ini` with type checking rules
  - [ ] Add `make typecheck` command
  - [ ] Start with gradual adoption (check specific modules)
  - [ ] Document type checking in DEVELOPER_GUIDE.md

- [ ] L2.4: Create development setup script [P1]
  - [ ] Create `scripts/setup_dev.sh` (and `.bat` for Windows)
  - [ ] Setup virtual environment
  - [ ] Install dependencies
  - [ ] Install pre-commit hooks
  - [ ] Run initial validation
  - [ ] Show setup completion message
  - [ ] Document setup process in README.md

- [ ] L2.5: Add Docker/devcontainer support [P3]
  - [ ] Create `Dockerfile` for development environment
  - [ ] Create `.devcontainer/devcontainer.json`
  - [ ] Include all dependencies and tools
  - [ ] Document Docker setup (optional)
  - [ ] Add to .gitignore if needed

**Win condition**: New developers can set up environment quickly with consistent tooling.

---

## M) Debugging & Observability

### M1. Debugging tools

- [ ] M1.1: Add debug mode [P1]
  - [ ] Add `--debug` flag to all CLI commands
  - [ ] Enable verbose logging (DEBUG level)
  - [ ] Save intermediate state to `debug/` directory
  - [ ] Log all config loads with file paths
  - [ ] Show random seed used for generation
  - [ ] Log all template rendering attempts
  - [ ] Add debug output formatting (structured logs)

- [ ] M1.2: Add logging configuration [P1]
  - [ ] Create `src/logging_config.py` with logging setup
  - [ ] Configure log levels (DEBUG, INFO, WARNING, ERROR)
  - [ ] Add file logging option (`--log-file`)
  - [ ] Format logs with timestamps and context
  - [ ] Add log rotation for file logs
  - [ ] Document logging in DEVELOPER_GUIDE.md

- [ ] M1.3: Add output inspection tool [P2]
  - [ ] Create `scripts/inspect_output.py`
  - [ ] Analyze generated HTML pages
  - [ ] Show template variables used
  - [ ] Check for missing variables
  - [ ] Validate HTML structure
  - [ ] Show keyword density per page
  - [ ] Export analysis as JSON

- [ ] M1.4: Add comparison tool [P2]
  - [ ] Create `scripts/compare_runs.py`
  - [ ] Compare outputs between two runs
  - [ ] Show diff of generated pages
  - [ ] Highlight changes in content
  - [ ] Compare quality gate results
  - [ ] Export comparison report

**Win condition**: Developers can easily debug issues and understand what's happening.

---

### M2. Observability and statistics

- [ ] M2.1: Add generation statistics [P1]
  - [ ] Track time per page generation
  - [ ] Track config usage frequency
  - [ ] Track template rendering stats
  - [ ] Track persona/keyword distribution
  - [ ] Show statistics summary at end of generation
  - [ ] Export statistics as JSON
  - [ ] Add `--stats` flag to show detailed stats

- [ ] M2.2: Add quality gate metrics export [P1]
  - [ ] Export quality gate results as CSV
  - [ ] Export quality gate results as JSON
  - [ ] Include timestamps and run metadata
  - [ ] Track metrics over time (if multiple runs)
  - [ ] Add `--metrics-file` option

- [ ] M2.3: Add performance profiling [P2]
  - [ ] Add `--profile` flag for performance profiling
  - [ ] Use `cProfile` or `py-spy` for profiling
  - [ ] Generate profiling reports
  - [ ] Identify bottlenecks
  - [ ] Document profiling in DEVELOPER_GUIDE.md

**Win condition**: Developers can monitor performance and understand system behavior.

---

## N) Documentation & Examples

### N1. Developer documentation

- [ ] N1.1: Create DEVELOPER_GUIDE.md [P1]
  - [ ] Document common workflows
  - [ ] Explain how to add new configs
  - [ ] Document debugging tips
  - [ ] Include architecture overview
  - [ ] Add troubleshooting section
  - [ ] Document all available tools and scripts
  - [ ] Include code examples

- [ ] N1.2: Create TROUBLESHOOTING.md [P1]
  - [ ] Document common errors and solutions
  - [ ] Add FAQ section
  - [ ] Include error message explanations
  - [ ] Add "How to report bugs" section
  - [ ] Document known issues and workarounds

- [ ] N1.3: Create ARCHITECTURE.md [P2]
  - [ ] Document data flow diagram
  - [ ] Explain component relationships
  - [ ] Document key design decisions
  - [ ] Show module dependencies
  - [ ] Include sequence diagrams for key flows

- [ ] N1.4: Improve code documentation [P1]
  - [ ] Add docstrings to all public functions
  - [ ] Include examples in docstrings
  - [ ] Add module-level `__init__.py` docstrings
  - [ ] Document complex algorithms
  - [ ] Add inline comments for non-obvious logic

**Win condition**: New developers can understand and contribute to the codebase quickly.

---

### N2. Examples and templates

- [ ] N2.1: Create config examples [P1]
  - [ ] Create `configs/examples/` directory
  - [ ] Add example configs for common use cases
  - [ ] Add commented examples showing best practices
  - [ ] Add minimal working examples
  - [ ] Link examples in documentation

- [ ] N2.2: Create template examples [P2]
  - [ ] Add template snippets library in `templates/snippets/`
  - [ ] Document common template patterns
  - [ ] Add example template contexts
  - [ ] Show conditional rendering examples
  - [ ] Document template variable usage

- [ ] N2.3: Add test examples [P2]
  - [ ] Create example test files
  - [ ] Show how to test config loading
  - [ ] Show how to test template rendering
  - [ ] Show how to test generation functions
  - [ ] Document testing best practices

**Win condition**: Developers have clear examples to follow for common tasks.

---

## O) Code Quality & Organization

### O1. Code organization

- [ ] O1.1: Extract magic numbers to constants [P2]
  - [ ] Create `src/constants.py` for magic strings/numbers
  - [ ] Extract hardcoded values to constants
  - [ ] Document constant meanings
  - [ ] Use constants throughout codebase

- [ ] O1.2: Add type aliases [P2]
  - [ ] Create type aliases for common types
  - [ ] Add `ShopDict`, `ConfigDict`, etc.
  - [ ] Use type aliases consistently
  - [ ] Document type aliases

- [ ] O1.3: Create utility modules [P2]
  - [ ] Create `src/utils/` directory
  - [ ] Move shared utilities to utils
  - [ ] Organize utilities by purpose
  - [ ] Document utility functions

- [ ] O1.4: Improve function organization [P2]
  - [ ] Group related functions into classes or modules
  - [ ] Extract common patterns into reusable functions
  - [ ] Improve function signatures for clarity
  - [ ] Add type hints where missing

**Win condition**: Code is well-organized and easy to navigate.

---

### O2. Template tooling

- [ ] O2.1: Add template linter [P2]
  - [ ] Create `scripts/lint_templates.py`
  - [ ] Check for missing variables
  - [ ] Check for unused variables
  - [ ] Validate template syntax
  - [ ] Check for common template errors
  - [ ] Add to pre-commit hooks

- [ ] O2.2: Add template preview tool [P2]
  - [ ] Create `scripts/preview_template.py`
  - [ ] Preview template with sample context
  - [ ] Show rendered output
  - [ ] Highlight template variables
  - [ ] Support multiple template formats

- [ ] O2.3: Generate template variable documentation [P2]
  - [ ] Create script to extract template variables
  - [ ] Generate documentation from templates
  - [ ] List all available variables per template
  - [ ] Show variable types and descriptions
  - [ ] Update automatically on template changes

**Win condition**: Template development is easier with validation and preview tools.

---

## Implementation Order (Recommended)

### Immediate (Quick Wins - Next 2 Weeks)
1. **K1.1**: Create Makefile with common commands
2. **K3.1**: Enhance config error messages
3. **K2.1**: Add verbose/quiet flags
4. **K2.2**: Add progress indicators
5. **N1.1**: Create DEVELOPER_GUIDE.md

### Short-term (Next Month)
6. **K3.2**: Improve quality gate error messages
7. **K3.3**: Add config validation CLI tool
8. **L1.1-L1.2**: Add pytest configuration and fixtures
9. **L2.1-L2.2**: Add pre-commit hooks and formatting
10. **M1.1-M1.2**: Add debug mode and logging

### Medium-term (Next 3 Months)
11. **L1.3-L1.4**: Parallel tests and coverage
12. **M1.3-M1.4**: Output inspection and comparison tools
13. **M2.1-M2.2**: Generation statistics and metrics
14. **N1.2-N1.3**: Troubleshooting and architecture docs
15. **O1.1-O1.2**: Code organization improvements

### Long-term (Nice to Have)
16. **K1.2-K1.3**: Dev helper script and aliases
17. **K2.3-K2.4**: Advanced CLI features
18. **L2.3-L2.5**: Type checking and Docker support
19. **N2.1-N2.3**: Examples and templates
20. **O2.1-O2.3**: Template tooling

---

## Quick "QoL Definition of Done"

### Core QoL Goals
- [ ] Makefile with common commands available
- [ ] Enhanced error messages with line numbers and suggestions
- [ ] Progress indicators for long operations
- [ ] Colored terminal output for better readability
- [ ] Debug mode with verbose logging
- [ ] Developer guide documentation
- [ ] Pre-commit hooks for validation
- [ ] Test fixtures and configuration

### Developer Experience Goals
- [ ] CLI is intuitive with helpful examples
- [ ] Config validation provides actionable feedback
- [ ] Testing is fast and easy
- [ ] Debugging tools available
- [ ] Documentation is comprehensive
- [ ] Code is well-organized

---

## Notes

- **Priority Rationale**:
  - **P1 (High)**: Immediate productivity gains (Makefile, error messages, progress bars)
  - **P2 (Medium)**: Quality improvements that enhance workflow
  - **P3 (Low)**: Nice-to-have polish that can wait

- **Integration with v4**: QoL improvements can be done in parallel with SEO work. Some items (like error messages) will help with v4 migration.

- **Dependencies**: Most QoL tasks are independent and can be done in any order. Some build on others (e.g., debug mode needs logging first).

---

**Last Updated**: 2026-01-12  
**Total Tasks**: 68  
**Can be done in parallel with v4**: ✅ Yes
