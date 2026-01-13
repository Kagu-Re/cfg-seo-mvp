# Cursor Rules Overview

This directory contains rule files that guide Cursor AI behavior for this codebase.

## Rule Files

### Core Rules (Always Active)
- **core.mdc**: Fundamental repo rules (synthetic data, stage gates, deterministic logic)
- **configs.mdc**: Config-first behavior, versioning, loading patterns
- **python-style.mdc**: Python coding conventions
- **templates.mdc**: Jinja template patterns, claims policy, conditional variables

### Feature-Specific Rules
- **migration.mdc**: Backward compatibility patterns, error handling, feature flags (v4+)
- **seo.mdc**: SEO implementation patterns, validation requirements (v4+)

## Rule Application

Rules are applied based on file globs:
- `**/*` - All files (core.mdc)
- `configs/**/*.yaml` - Config files (configs.mdc)
- `src/seo/**/*.py` - SEO modules (seo.mdc)
- `templates/**/*.html` - Templates (templates.mdc, migration.mdc)

## New Rules Added (v4)

### migration.mdc
**Purpose**: Enforce backward compatibility and migration patterns

**Key Patterns**:
- Optional function parameters (default to None)
- Try/except error handling with fallbacks
- Template conditional blocks for new variables
- Config loading with graceful fallback
- Feature flags in site.yaml
- Performance benchmarking requirements

**Why**: v4 adds many new features (SEO, content enhancement) that must not break existing functionality.

### seo.mdc
**Purpose**: Standardize SEO implementation and validation

**Key Patterns**:
- Meta description uniqueness (<5% duplicates)
- Keyword density limits (<2% threshold)
- Structured data with synthetic warnings
- Open Graph tag requirements
- FAQ schema markup
- Validation requirements

**Why**: SEO features need consistent implementation and validation to avoid penalties.

### Updated Rules

#### templates.mdc
- Added requirement for conditional blocks around new template variables
- Prevents UndefinedError if generation fails

#### configs.mdc
- Added config versioning requirement (version: "1.0")
- Added graceful fallback loading pattern
- Standardizes config loading across new configs

## Usage

Cursor AI will automatically apply these rules when:
- Editing files matching the glob patterns
- Generating code in relevant directories
- Making changes that affect multiple files

## Rule Maintenance

When adding new features:
1. Check if existing rules cover the pattern
2. If not, add to appropriate rule file or create new one
3. Update this README
4. Document in relevant patch TODO

## Rule Dependencies

- **migration.mdc** depends on **core.mdc** (synthetic data policy)
- **seo.mdc** depends on **configs.mdc** (config loading patterns)
- **templates.mdc** depends on **core.mdc** (claims policy)
