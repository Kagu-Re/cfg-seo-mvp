# Template Context Structure (v3 Baseline)

**Documentation Date**: 2026-01-12  
**Version**: v3 (baseline before v4 SEO enhancements)  
**Purpose**: Document all template variables available to Jinja templates before v4 changes

---

## Common Context Variables (All Pages)

### `site` (Dict)
Site-wide configuration from `configs/site.yaml`:
- `name`: Site name (string)
- `base_url`: Base URL for site (string)
- `demo_mode`: Boolean indicating synthetic/demo content

### `persona` (Dict)
Persona information (from `configs/personas.yaml`):
- `id`: Persona identifier (string)
- `title`: Persona display name (string)
- `tagline`: Persona tagline (string)
- `description`: Persona description (string, optional)
- All other persona fields from config

### `page` (Dict)
Page-specific metadata:
- `title`: Page title (string) - Used in `<title>` tag
- `h1`: Main heading text (string)
- `generated_at`: Generation timestamp (string, e.g., "2026-01-12")
- `primary_keyword`: Primary keyword for page (string, may be empty for home/hub pages)
- `tip`: Tip text for keyword pages (string, optional)

**Note**: v4 will add:
- `meta_description`: Meta description (string, optional) - NEW in v4
- `faqs`: List of FAQ objects (List[Dict], optional) - NEW in v4

### `urls` (Dict)
URL helpers for navigation:
- `home`: Home page URL (string)
- `persona_hub`: Persona hub page URL (string, optional)

### `labels` (Dict)
Claim labels from `configs/claims_policy.yaml`:
- Various label definitions for trait chips

---

## Home Page (`templates/pages/home.html`)

**Context Variables**:
- `site`: Site config
- `persona`: Minimal persona object (title: "Home", tagline: "Pick a persona to explore.")
- `page`: `{"title": "{site_name} — Home", "h1": site_name, "generated_at": "...", "primary_keyword": ""}`
- `urls`: `{"home": "/", "persona_hub": null}`

---

## Persona Hub Page (`templates/pages/persona_hub.html`)

**Context Variables**:
- `site`: Site config
- `persona`: Full persona object
- `page`: `{"title": "{persona.title} — hub", "h1": persona.title, "generated_at": "...", "primary_keyword": ""}`
- `urls`: `{"home": "/", "persona_hub": "/personas/{persona.id}/"}`
- `pages`: List of hub items (keyword pages for this persona)

---

## Keyword Feed Page (`templates/feeds/noodle_feed.html`)

**Context Variables**:
- `site`: Site config
- `persona`: Full persona object
- `page`: 
  ```python
  {
    "title": "{keyword} — {city} ({persona.title})",
    "h1": keyword,
    "generated_at": "...",
    "primary_keyword": keyword,
    "tip": tip_text  # Generated tip for keyword
  }
  ```
- `urls`: `{"home": "/", "persona_hub": "/personas/{persona.id}/"}`
- `shops`: List of shop view dictionaries (top N shops for keyword)
  - Each shop view includes: `name`, `area`, `price_band`, `persona_score`, `href`, `chips`, `verdict`, `highlights`, `signature_dish`
- `internal_links`: List of related keyword links
  - Each link: `{"href": url, "text": keyword}`

---

## Shop Detail Page (`templates/pages/shop_detail.html`)

**Context Variables**:
- `site`: Site config
- `persona`: Full persona object
- `page`: 
  ```python
  {
    "title": "{shop.name} — {persona.title}",
    "h1": shop.name,
    "generated_at": "...",
    "primary_keyword": shop_keyword or ""
  }
  ```
- `urls`: `{"home": "/", "persona_hub": "/personas/{persona.id}/"}`
- `labels`: Claim labels
- `shop`: Shop data dictionary
  - `name`: Shop name (string)
  - `area`: Shop area/location (string)
  - `price_band`: Price range (string)
  - `truth_notes`: Truth notes (string)
  - `chips`: List of trait chips
    - Each chip: `{"label": str, "value": str, "confidence": float}`
  - `menu`: List of menu item dictionaries
    - Each item: `{"name": str, "description": str, "price": str, ...}`
  - `signature_dish`: Signature dish name (string, optional)
  - `signature_dish_description`: Signature dish description (string, optional)
  - `descriptions`: Shop descriptions object
    - `front`: List of description components (optional)
    - `interior`: List of description components (optional)
    - `atmosphere`: List of description components (optional)
  - `reviews`: List of shop reviews (optional)
    - Each review: Review object dictionary

**Note**: v4 will add:
- `shop.structured_data`: JSON-LD structured data (Dict, optional) - NEW in v4

- `menu_item_reviews`: Dictionary mapping menu item IDs to review lists (optional)
- `related_keywords`: List of related keyword links
  - Each link: `{"href": url, "text": keyword}`

---

## Template Variable Usage Patterns

### Conditional Rendering (Current)
Templates use conditionals for optional data:
```jinja
{% if shop.descriptions %}
  <!-- render descriptions -->
{% endif %}

{% if shop.signature_dish %}
  <!-- render signature dish -->
{% endif %}
```

### v4 Pattern (New Variables)
All new template variables must be wrapped in conditionals:
```jinja
{% if page.meta_description %}
  <meta name="description" content="{{ page.meta_description }}">
{% endif %}

{% if shop.structured_data %}
  <script type="application/ld+json">
    {{ shop.structured_data|tojson }}
  </script>
{% endif %}

{% if page.faqs %}
  <!-- render FAQs -->
{% endif %}
```

---

## Migration Notes for v4

1. **New Variables Are Optional**: All v4 additions use `Optional[...]` types and conditional rendering
2. **Backward Compatibility**: Templates must render correctly without new variables
3. **Fallback Behavior**: Pipeline provides fallbacks (None, empty list, etc.) when generation fails
4. **Error Handling**: Try/except blocks in pipeline catch errors and log warnings

---

## File Locations

- **Template Context Creation**: `src/pipeline/generate_pages.py`
  - Home page: Line ~194
  - Persona hub: Line ~220
  - Keyword feed: Line ~255-270
  - Shop detail: Line ~353-373

- **Base Template**: `templates/base/layout.html`
  - Uses: `page.title`, `page.h1`, `persona.title`, `persona.tagline`, `urls`, `site.demo_mode`, `page.generated_at`

---

**Last Updated**: 2026-01-12 (v3 baseline, before v4 SEO enhancements)
