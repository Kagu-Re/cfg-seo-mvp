# Template-Based Content Generation Guide

**Version**: v3+ (Config-Based Generation)  
**Last Updated**: 2026-01-12

---

## Overview

This system generates content using config-based templates instead of hardcoded logic. This allows customization without code changes.

### Config-Based vs AI Generation

- **Config-Based (Default)**: Uses YAML configs (`phrase_templates.yaml`, `sentence_patterns.yaml`) to generate descriptions
- **AI Generation (Optional)**: Uses Ollama/LLM to enhance descriptions (disabled by default, controlled by `configs/site.yaml`)

---

## How It Works

### 1. Phrase Templates

**File**: `configs/phrase_templates.yaml`

Defines reusable descriptive language:
- Spice levels (high, medium, low, etc.)
- Oiliness levels
- Preparation styles
- Persona-specific tones

**Example**:
```yaml
spice_levels:
  high:
    adjectives: ["boldly spiced", "fiery", "intensely spiced"]
```

### 2. Sentence Patterns

**File**: `configs/sentence_patterns.yaml`

Defines sentence structures with placeholders:
- Shop description patterns (front, interior, kitchen, ingredients)
- Menu item patterns (base, enhanced, signature)

**Example**:
```yaml
menu_item_patterns:
  base_description:
    patterns:
      - "{{protein_desc}} {{noodle_desc}} soup in {{broth_desc}} broth"
```

### 3. Placeholder Substitution

Placeholders are replaced with actual values:
- `{{var}}` — simple substitution
- `{{var|filter}}` — apply filter (title, capitalize, lower, upper)

**Available Filters**:
- `title` — Title case
- `capitalize` — Capitalize first letter
- `lower` — Lowercase
- `upper` — Uppercase

---

## Adding New Phrases

### Step 1: Edit phrase_templates.yaml

Add adjectives, adverbs, or phrases to the appropriate section:

```yaml
spice_levels:
  high:
    adjectives: ["boldly spiced", "fiery", "YOUR_NEW_ADJECTIVE"]
```

### Step 2: Validate

```bash
python -c "from src.config.description_loaders import load_phrase_templates, validate_phrase_templates; config = load_phrase_templates(); print('Valid:', validate_phrase_templates(config))"
```

### Step 3: Test

Generate pages and check that new phrases appear:
```bash
python -m src.pipeline.generate_pages --out output_test
```

---

## Creating New Sentence Patterns

### Step 1: Edit sentence_patterns.yaml

Add pattern to the appropriate section:

```yaml
menu_item_patterns:
  base_description:
    patterns:
      - "{{protein_desc}} {{noodle_desc}} soup in {{broth_desc}} broth"
      - "YOUR_NEW_PATTERN: {{protein_desc|title}} with {{noodle_desc}}"
```

### Step 2: Ensure Context Variables Exist

Pattern placeholders must match available context variables:
- For menu items: `protein_desc`, `noodle_desc`, `broth_desc`, `spice_desc`, `oil_desc`
- For shop descriptions: `appearance`, `location`, `cleanliness`, `seating`, `atmosphere`

### Step 3: Validate

```bash
python -c "from src.config.description_loaders import load_sentence_patterns, validate_sentence_patterns; config = load_sentence_patterns(); print('Valid:', validate_sentence_patterns(config))"
```

### Step 4: Test

Generate pages and verify patterns are used correctly.

---

## Persona-Aware Language Customization

### How Persona Language Works

Each persona has a `language_style` in `configs/personas.yaml`:

```yaml
personas:
  - id: "nomad_focus"
    language_style:
      preferred_adjectives: ["quiet", "fast", "reliable"]
      emphasis_phrases: ["perfect for work", "quiet atmosphere"]
      tone: "professional, straightforward"
```

### Using Persona Language

1. **In Description Generation**: Persona preferences weight component selection
2. **In Meta Descriptions**: Persona adjectives are used in meta description generation
3. **In SEO Chips**: Persona weights influence keyword variant selection

### Customizing Persona Language

Edit `configs/personas.yaml`:

```yaml
personas:
  - id: "your_persona"
    language_style:
      preferred_adjectives: ["your", "adjectives", "here"]
      emphasis_phrases: ["your", "key", "phrases"]
      tone: "your tone description"
```

---

## SEO Integration (v4+)

### SEO Chips

**File**: `configs/seo_chips.yaml`

Defines keyword variants for natural integration:

```yaml
keywords:
  "quiet noodle shop":
    primary: "quiet noodle shop"
    synonyms: ["peaceful noodle shop", "calm noodle shop"]
    semantic_terms: ["work-friendly", "laptop-friendly"]
```

### Keyword Weaving

Keywords are naturally integrated into content:
- Respects 2% keyword density limit
- Uses persona weighting for variant selection
- Controlled by feature flag: `configs/site.yaml` → `seo.use_keyword_weaving`

### Adding SEO Keywords

1. Add keyword entry to `configs/seo_chips.yaml`
2. Define synonyms, semantic terms, long-tail patterns
3. Add persona weights if persona-specific
4. Validate: `python -c "from src.config.description_loaders import load_seo_chips, validate_seo_chips; config = load_seo_chips(); print('Valid:', validate_seo_chips(config))"`

---

## Best Practices

### 1. Keep Phrases Natural

- Use natural, readable language
- Avoid keyword stuffing
- Match persona tone

### 2. Use Appropriate Filters

- `{{var|title}}` for proper nouns
- `{{var|capitalize}}` for sentence starts
- `{{var|lower}}` for consistency

### 3. Test Changes

- Always validate configs after changes
- Generate test pages to verify output
- Check quality gates: `python -m src.quality.run_all`

### 4. Maintain Uniqueness

- Vary patterns to avoid duplicate descriptions
- Use multiple patterns per section
- Test uniqueness: `python -m pytest tests/test_integration_uniqueness.py`

### 5. Persona Alignment

- Ensure language matches persona characteristics
- Use persona-specific adjectives
- Test with different personas

---

## Troubleshooting

### Phrases Not Appearing

1. **Check config loading**: Verify config file loads without errors
2. **Check validation**: Run validation functions
3. **Check usage**: Ensure phrases are referenced in code
4. **Check random seed**: Same seed = same output (deterministic)

### Patterns Not Working

1. **Check placeholder syntax**: Must be `{{var}}` or `{{var|filter}}`
2. **Check context variables**: Ensure variables exist in context
3. **Check filter names**: Must be valid (title, capitalize, lower, upper)
4. **Check pattern selection**: Multiple patterns = random selection

### Persona Language Not Applied

1. **Check persona parameter**: Ensure persona is passed to generation functions
2. **Check language_style**: Verify persona has `language_style` section
3. **Check weighting**: Persona preferences weight selection, don't guarantee usage

### SEO Keywords Not Integrated

1. **Check feature flag**: `configs/site.yaml` → `seo.use_keyword_weaving: true`
2. **Check SEO chips**: Verify `configs/seo_chips.yaml` loads correctly
3. **Check density**: Keywords stop integrating if density ≥2%
4. **Check persona**: Persona weighting affects variant selection

---

## Examples

### Example 1: Adding a New Spice Adjective

```yaml
# configs/phrase_templates.yaml
spice_levels:
  medium:
    adjectives: ["moderately spiced", "balanced spice", "seasoned", "well-seasoned"]
```

### Example 2: Creating a Custom Menu Pattern

```yaml
# configs/sentence_patterns.yaml
menu_item_patterns:
  base_description:
    patterns:
      - "{{protein_desc}} {{noodle_desc}} soup in {{broth_desc}} broth"
      - "Chef's special: {{protein_desc|title}} {{noodle_desc}} with {{broth_desc|title}} broth"
```

### Example 3: Adding Persona-Specific Language

```yaml
# configs/personas.yaml
personas:
  - id: "foodie_explorer"
    language_style:
      preferred_adjectives: ["artisanal", "crafted", "gourmet", "authentic"]
      emphasis_phrases: ["hand-crafted", "traditional recipe", "artisan preparation"]
      tone: "enthusiastic, detailed"
```

---

## Related Documentation

- `docs/CONFIGS.md` — Complete config file documentation
- `docs/TEMPLATE_CONTEXT_BASELINE.md` — Template variable reference
- `PATCH_TODO_v4.md` — v4 enhancement tasks

---

**For questions or issues**: Check troubleshooting section above or review existing config examples.
