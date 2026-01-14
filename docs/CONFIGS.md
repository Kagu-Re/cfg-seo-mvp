# Config files

## Core Configuration Files

- `configs/site.yaml` — site name, city slug, counts, paths, quality thresholds, SEO settings.
- `configs/personas.yaml` — persona registry: weights, targets, keyword themes, language styles.
- `configs/traits.yaml` — trait dictionary: IDs + labels + good direction.
- `configs/keyword_map.yaml` — modifier lists and expansion rules.
- `configs/injection_rules.yaml` — keyword insertion constraints and required sections.
- `configs/claims_policy.yaml` — assert/hint thresholds and confidence labels.

## Description Generation Configs (v3+)

- `configs/phrase_templates.yaml` — reusable descriptive language (spice, oiliness, preparation styles).
- `configs/sentence_patterns.yaml` — sentence structure patterns with placeholder substitution.
- `configs/taxonomy.yaml` — descriptive attributes for proteins, noodles, broths (descriptive_adjectives, descriptive_phrases).

## SEO Configuration (v4+)

- `configs/seo_chips.yaml` — keyword variants, synonyms, semantic terms, and persona weighting.

---

## phrase_templates.yaml

Centralizes reusable descriptive language for content generation.

### Structure

```yaml
spice_levels:
  high:
    adjectives: ["boldly spiced", "fiery", "intensely spiced"]
    adverbs: ["boldly", "fiery", "intensely"]
    nouns: ["heat", "fire", "spice"]
  # ... medium_high, medium, low_medium, low

oiliness_levels:
  high:
    adjectives: ["rich and indulgent", "full-bodied", "creamy"]
    phrases: ["rich and indulgent", "full-bodied", "creamy and satisfying"]
  # ... medium_high, medium, low_medium, low

preparation_styles:
  signature:
    prefixes: ["House specialty", "Signature preparation"]
    suffixes: ["specialty", "signature", "unique preparation"]
  # ... common, traditional, modern

menu_item_templates:
  # Templates for menu item descriptions
  # ...

persona_tones:
  nomad_focus:
    adjectives: ["efficient", "reliable", "consistent"]
  # ... other personas
```

### Usage

Phrase templates are used by `enhance_menu_item_description()` and other description generators to select appropriate descriptive language based on:
- Spice level (from shop modifiers or traits)
- Oiliness level (from shop modifiers or traits)
- Preparation style (from shop modifiers)
- Persona preferences (from persona language_style)

### Adding New Phrases

1. Add adjectives/adverbs/nouns to the appropriate level in `spice_levels` or `oiliness_levels`
2. Add new preparation styles to `preparation_styles`
3. Add persona-specific tones to `persona_tones`
4. Run validation: `python -m src.config.description_loaders validate_phrase_templates`

---

## sentence_patterns.yaml

Defines reusable sentence patterns with placeholder substitution for shop and menu item descriptions.

### Structure

```yaml
shop_description_patterns:
  front:
    patterns:
      - "{{appearance}}. {{location}}."
      - "{{appearance}} with {{location}}."
  interior:
    patterns:
      - "{{cleanliness}}. {{seating}}. {{atmosphere}}."
  # ... kitchen, ingredients

menu_item_patterns:
  base_description:
    patterns:
      - "{{protein_desc}} {{noodle_desc}} soup in {{broth_desc}} broth"
  enhanced_description:
    patterns:
      - "{{base}}. {{spice_desc|capitalize}} with {{oil_desc}} broth."
```

### Placeholder Syntax

- `{{var}}` — simple substitution
- `{{var|filter}}` — apply filter (title, capitalize, lower, upper)

### Available Filters

- `title` — Title case (first letter of each word)
- `capitalize` — Capitalize first letter
- `lower` — Lowercase
- `upper` — Uppercase

### Usage

Sentence patterns are applied by `_apply_sentence_patterns()` in `src/synth/descriptions.py` to combine description components into full sentences.

### Adding New Patterns

1. Add pattern strings to the appropriate section (`shop_description_patterns` or `menu_item_patterns`)
2. Use placeholders that match available context variables
3. Use filters to format values: `{{var|capitalize}}`
4. Run validation: `python -m src.config.description_loaders validate_sentence_patterns`

---

## taxonomy.yaml — Descriptive Attributes

The taxonomy file includes descriptive attributes for proteins, noodles, and broths used in description generation.

### Structure

```yaml
proteins:
  categories:
    - id: "pork"
      label: "Pork"
      descriptive_adjectives: ["tender", "succulent", "flavorful", "rich"]
      preparation_verbs: ["braised", "roasted", "simmered", "stewed"]
      # ... variants, common flag

noodles:
  categories:
    - id: "rice_noodle"
      label: "Rice Noodle"
      descriptive_adjectives: ["smooth", "silky", "light", "delicate"]
      # ... variants

broths:
  categories:
    - id: "clear_broth"
      label: "Clear Broth"
      descriptive_phrases: ["light and clear", "delicate flavor", "clean taste"]
      # ... variants
```

### Descriptive Attributes

- **descriptive_adjectives**: Adjectives used to describe proteins and noodles (e.g., "tender", "silky")
- **descriptive_phrases**: Phrases used to describe broths (e.g., "light and clear")
- **preparation_verbs**: Verbs describing how proteins are prepared (e.g., "braised", "roasted")
- **texture_descriptors**: Additional texture descriptions (if present)

### Usage

These attributes are used by:
- `generate_menu_item_description()` to create base descriptions
- `enhance_menu_item_description()` to add descriptive language
- Description taxonomy components for ingredient descriptions

### Adding New Attributes

1. Add `descriptive_adjectives` to protein/noodle categories
2. Add `descriptive_phrases` to broth categories
3. Add `preparation_verbs` to protein categories
4. Ensure attributes match the category's characteristics

---

## personas.yaml — language_style

Each persona includes a `language_style` section that defines preferred language for content generation.

### Structure

```yaml
personas:
  - id: "nomad_focus"
    language_style:
      preferred_adjectives: ["quiet", "fast", "reliable", "consistent", "clean"]
      emphasis_phrases: ["perfect for work", "quiet atmosphere", "fast service"]
      tone: "professional, straightforward"
```

### Fields

- **preferred_adjectives**: List of adjectives preferred by this persona (used in description generation)
- **emphasis_phrases**: Key phrases to emphasize for this persona
- **tone**: Overall tone description (e.g., "professional, straightforward", "casual, friendly")

### Usage

Language style is used by:
- `generate_shop_descriptions()` to weight component selection (when persona provided)
- `enhance_menu_item_description()` to select persona-appropriate language
- Meta description generation to add persona-specific language
- SEO chip selection to weight keyword variants

### Adding Language Styles

1. Add `language_style` section to persona definition
2. Include `preferred_adjectives`, `emphasis_phrases`, and `tone`
3. Ensure language matches persona's characteristics and target audience

---

## seo_chips.yaml (v4+)

Defines keyword variants, synonyms, semantic terms, and long-tail patterns for natural keyword integration.

### Structure

```yaml
version: "1.0"

keywords:
  "quiet noodle shop":
    primary: "quiet noodle shop"
    synonyms:
      - "peaceful noodle shop"
      - "calm noodle shop"
    semantic_terms:
      - "work-friendly"
      - "laptop-friendly"
      - "quiet atmosphere"
    long_tail_patterns:
      - "quiet noodle shop for work"
      - "peaceful noodle restaurant for lunch"

persona_weights:
  nomad_focus:
    "quiet noodle shop": 1.5
    "fast lunch noodles": 1.4
    # ...

semantic_clusters:
  quiet_work:
    - "quiet"
    - "peaceful"
    - "work-friendly"
    # ...
```

### Fields

- **keywords**: Dictionary mapping primary keywords to variants
  - `primary`: The primary keyword
  - `synonyms`: Alternative keyword phrases
  - `semantic_terms`: Related semantic terms
  - `long_tail_patterns`: Long-tail keyword patterns (can include `[area]` placeholder)
- **persona_weights**: Persona-specific keyword weighting (higher = more preferred)
- **semantic_clusters**: Groups of related semantic terms

### Usage

SEO chips are used by:
- `select_seo_chips()` to select keyword variants based on persona preferences
- `weave_keywords()` to naturally integrate keywords into content
- Keyword density validation to ensure <2% threshold

### Adding SEO Chips

1. Add keyword entry to `keywords` section with `primary`, `synonyms`, `semantic_terms`, `long_tail_patterns`
2. Add persona weights to `persona_weights` section
3. Add semantic clusters to `semantic_clusters` if needed
4. Ensure `version: "1.0"` field is present
5. Run validation: `python -m src.config.description_loaders validate_seo_chips`

---

## Template Context Structure (v4+)

Template context variables available to Jinja templates. See `docs/TEMPLATE_CONTEXT_BASELINE.md` for full documentation.

### Common Variables (All Pages)

- `site`: Site configuration (name, base_url, demo_mode)
- `persona`: Persona information (id, title, tagline, etc.)
- `page`: Page metadata
  - `title`: Page title (optimized for SEO, ≤60 chars)
  - `h1`: Main heading
  - `generated_at`: Generation timestamp
  - `primary_keyword`: Primary keyword
  - `meta_description`: Meta description (145-160 chars, optional) **NEW in v4**
  - `tip`: Tip text (keyword pages only)
- `urls`: URL helpers (home, persona_hub)
- `labels`: Claim labels from claims_policy.yaml

### Shop Detail Pages

- `shop`: Shop data
  - `name`, `area`, `price_band`, `truth_notes`
  - `chips`: Trait chips
  - `menu`: Menu items
  - `signature_dish`, `signature_dish_description`
  - `descriptions`: Shop descriptions (front, interior, kitchen, ingredients)
  - `reviews`: Shop reviews
  - `structured_data`: JSON-LD structured data (optional) **NEW in v4**

### Conditional Rendering

All new v4 template variables use conditional blocks:

```jinja
{% if page.meta_description %}
  <meta name="description" content="{{ page.meta_description }}">
{% endif %}

{% if shop.structured_data %}
  <script type="application/ld+json">
    {{ shop.structured_data|tojson(indent=2) }}
  </script>
{% endif %}
```

This ensures backward compatibility if variables are not present.

---

## Config Loading and Validation

### Loading Functions

All config loaders are in `src/config/description_loaders.py`:

- `load_phrase_templates()` — Loads phrase_templates.yaml with fallback
- `load_sentence_patterns()` — Loads sentence_patterns.yaml with fallback
- `load_seo_chips()` — Loads seo_chips.yaml with fallback (v4+)

### Validation Functions

- `validate_phrase_templates(config)` — Validates phrase templates structure
- `validate_sentence_patterns(config)` — Validates sentence patterns structure
- `validate_seo_chips(config)` — Validates SEO chips structure (v4+)

### Error Handling

All loaders use graceful fallback:
- Returns `None` if config file not found
- Returns `None` if validation fails
- Logs warnings but doesn't crash generation
- Generation continues with fallback behavior

### Versioning

New configs (v4+) include `version` field:
- `seo_chips.yaml`: `version: "1.0"`
- Future configs should follow semantic versioning

---

## Examples

### Adding a New Spice Level Adjective

```yaml
# configs/phrase_templates.yaml
spice_levels:
  high:
    adjectives: ["boldly spiced", "fiery", "intensely spiced", "NEW_ADJECTIVE"]
```

### Creating a New Sentence Pattern

```yaml
# configs/sentence_patterns.yaml
menu_item_patterns:
  base_description:
    patterns:
      - "{{protein_desc}} {{noodle_desc}} soup in {{broth_desc}} broth"
      - "NEW_PATTERN: {{protein_desc|title}} with {{noodle_desc}}"
```

### Adding a New SEO Keyword

```yaml
# configs/seo_chips.yaml
keywords:
  "new keyword":
    primary: "new keyword"
    synonyms: ["alternative phrase", "related term"]
    semantic_terms: ["related concept", "associated idea"]
    long_tail_patterns: ["new keyword in [area]"]
```

---

**Last Updated**: 2026-01-12 (v4 SEO enhancements)
