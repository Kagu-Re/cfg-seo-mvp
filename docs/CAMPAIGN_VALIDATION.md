# Campaign Generation Validation Guide (Phase 1-5)

This guide covers how to validate and test the campaign generation implementation through Phase 5.

## Quick Start

### 1. Automated Validation Script

Run the comprehensive validation script:

```bash
# Basic validation (fast)
python scripts/validate_campaigns.py

# Verbose output (see details)
python scripts/validate_campaigns.py --verbose

# Include end-to-end generation test
python scripts/validate_campaigns.py --generate-test
```

### 2. Run Pytest Tests

```bash
# Run all campaign tests
pytest tests/test_campaigns.py -v

# Run only unit tests
pytest tests/test_campaigns.py -v -m "unit"

# Run integration tests
pytest tests/test_campaigns.py -v -m "integration"

# Run with coverage
pytest tests/test_campaigns.py --cov=src/pipeline/generate_campaigns --cov=src/pipeline/campaign_selector --cov=src/config/campaign_loader
```

## Validation Checklist

### Phase 1: Config & Schema ✅

- [ ] **Config Loading**
  ```bash
  python -c "from src.config.campaign_loader import load_campaigns; campaigns = load_campaigns('configs/campaigns.yaml'); print(f'Loaded {len(campaigns)} campaigns')"
  ```
  
- [ ] **Schema Validation**
  - Campaign models validate correctly
  - Invalid configs are rejected with helpful errors
  - All required fields are present

### Phase 2: Selection Logic ✅

- [ ] **Shop Selection**
  ```python
  from src.pipeline.campaign_selector import select_shops_for_campaign
  # Test shop_promotion campaigns
  ```

- [ ] **Item Selection**
  ```python
  from src.pipeline.campaign_selector import select_items_for_campaign
  # Test item_promotion campaigns
  ```

- [ ] **Selection Methods**
  - `score_based`: Selects top N by score
  - `top_k`: Same as score_based
  - `random_sample`: Random selection from qualified shops

### Phase 3: Ad Templates ✅

- [ ] **Template Existence**
  ```bash
  ls templates/ads/*.html
  ```
  
- [ ] **Template Rendering**
  ```python
  from src.render.env import make_env
  env = make_env("templates")
  template = env.get_template("ads/shop_promotion_a.html")
  html = template.render(...)
  ```

### Phase 4: Landing Pages ✅

- [ ] **Template Existence**
  ```bash
  ls templates/pages/campaign_landing*.html
  ```

- [ ] **Template Rendering**
  ```python
  template = env.get_template("pages/campaign_landing_a.html")
  html = template.render(...)
  ```

### Phase 5: Generation Pipeline ✅

- [ ] **End-to-End Generation**
  ```bash
  python -m src.pipeline.generate_campaigns --config configs/site.yaml --campaigns configs/campaigns.yaml --out output_test
  ```

- [ ] **Output Files**
  ```bash
  # Check manifest
  cat output_test/campaigns/campaign_manifest.json
  
  # Check ad files
  ls output_test/campaigns/*/ads/*.html
  
  # Check landing pages
  ls output_test/campaigns/*/landing/*.html
  ```

- [ ] **Manifest Validation**
  ```bash
  python -c "import json; from pathlib import Path; m = json.loads(Path('output_test/campaigns/campaign_manifest.json').read_text()); print(f\"Campaigns: {len(m['campaigns'])}\"); [print(f\"  - {c['campaign_id']}: {len(c['variations'])} variations\") for c in m['campaigns']]"
  ```

## Manual Testing Steps

### Step 1: Verify Configs Load

```bash
python -c "
from src.config.campaign_loader import load_campaigns
campaigns = load_campaigns('configs/campaigns.yaml')
print(f'✓ Loaded {len(campaigns)} campaigns')
for c in campaigns:
    print(f'  - {c.id}: {c.name} ({c.campaign_type})')
"
```

### Step 2: Test Selection Logic

```bash
python -c "
from src.config.campaign_loader import load_campaigns
from src.config.loader import load_yaml
from src.schema.models import Persona
from src.synth.generate import generate_shops
from src.pipeline.campaign_selector import select_shops_for_campaign

campaigns = load_campaigns('configs/campaigns.yaml')
campaign = campaigns[0]
personas_cfg = load_yaml('configs/personas.yaml')
persona = Persona(**[p for p in personas_cfg['personas'] if p['id'] == campaign.persona_id][0])
shops = generate_shops('Chiang Mai', ['Old City'], 10, 1337)
selected = select_shops_for_campaign(campaign, shops, persona)
print(f'✓ Selected {len(selected)} shops')
for shop, score in selected[:3]:
    print(f'  - {shop.name}: {score:.1f}')
"
```

### Step 3: Test Template Rendering

```bash
python -c "
from src.render.env import make_env
env = make_env('templates')
template = env.get_template('ads/shop_promotion_a.html')
html = template.render(
    campaign={'headline': 'Test', 'cta_text': 'Test', 'target_keyword': 'test'},
    shop={'name': 'Test Shop', 'area': 'Old City', 'place_id': 'test', 'price_band': '\$'},
    persona={'id': 'test', 'title': 'Test', 'tagline': 'Test'},
    landing_url='test.html'
)
print(f'✓ Template rendered ({len(html)} chars)')
"
```

### Step 4: Run Full Generation

```bash
# Generate campaigns
python -m src.pipeline.generate_campaigns --config configs/site.yaml --campaigns configs/campaigns.yaml --out output_test --verbose

# Check output
ls -la output_test/campaigns/
cat output_test/campaigns/campaign_manifest.json | python -m json.tool | head -50
```

### Step 5: Verify Output Structure

```bash
# Check directory structure
tree output_test/campaigns/ -L 3

# Check files exist
find output_test/campaigns -name "*.html" | wc -l

# Verify manifest
python -c "
import json
from pathlib import Path
manifest = json.loads(Path('output_test/campaigns/campaign_manifest.json').read_text())
print(f'Campaigns: {len(manifest[\"campaigns\"])}')
for c in manifest['campaigns']:
    print(f'  {c[\"campaign_id\"]}:')
    print(f'    - Shops: {len(c[\"selected_shops\"])}')
    print(f'    - Items: {len(c[\"selected_items\"])}')
    print(f'    - Variations: {len(c[\"variations\"])}')
"
```

## Expected Output Structure

```
output_test/
└── campaigns/
    ├── campaign_manifest.json
    ├── nomad_focus_quiet_lunch/
    │   ├── ads/
    │   │   ├── ad_000_headline_focus_shop_xxx.html
    │   │   ├── ad_000_cta_style_shop_xxx.html
    │   │   └── ...
    │   └── landing/
    │       ├── landing_000_headline_focus.html
    │       ├── landing_000_cta_style.html
    │       └── ...
    └── signature_dish_promo/
        ├── ads/
        └── landing/
```

## Common Issues & Solutions

### Issue: "No campaigns loaded"
**Solution**: Check `configs/campaigns.yaml` exists and has valid YAML structure.

### Issue: "Persona not found"
**Solution**: Ensure persona_id in campaign config matches persona ID in `configs/personas.yaml`.

### Issue: "Template not found"
**Solution**: Check template paths in `campaigns.yaml` match actual template files.

### Issue: "No shops/items selected"
**Solution**: Check selection criteria (filters, min_score) aren't too restrictive.

### Issue: "Manifest not created"
**Solution**: Check write permissions on output directory.

## Performance Validation

```bash
# Time the generation
time python -m src.pipeline.generate_campaigns --quiet --out output_test

# Check file sizes
du -sh output_test/campaigns/*/ads/
du -sh output_test/campaigns/*/landing/
```

## Integration with CI/CD

Add to your CI pipeline:

```yaml
# Example GitHub Actions
- name: Validate Campaigns
  run: |
    python scripts/validate_campaigns.py --generate-test
    pytest tests/test_campaigns.py -v
```

## Next Steps

After validating Phase 1-5:
1. ✅ Phase 1-5 validated
2. ⏭️ Phase 6: A/B Testing (winner tracking refinement)
3. ⏭️ Phase 7: URL & SEO (campaign URLs, sitemap integration)
4. ⏭️ Phase 8: Validation (config validation, output checks)

---

**Last Updated**: 2026-01-13  
**Status**: Phase 1-5 Complete ✅
