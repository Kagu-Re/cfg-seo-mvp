# Rhythm & Persuasion Demo Campaign Guide

## Overview

The **rhythm_persuasion_demo** campaign is designed to showcase the new rhythm-aware and persuasion-aware generation system in action. It demonstrates:

1. **Rhythm-Aware Generation**: Multi-sentence descriptions with varied sentence lengths and punctuation diversity
2. **Persuasion Balance**: Content that respects urgency ratios and social proof requirements
3. **A/B Testing**: Multiple variations (4) with different messaging approaches
4. **Mixed Campaign Type**: Both shop and item promotions in one campaign

## Campaign Configuration

### Campaign ID
`rhythm_persuasion_demo`

### Campaign Type
`mixed` - Promotes both shops and signature dishes

### Persona
`local_explorer` - Targets users seeking authentic local experiences

### Selection Criteria
- **Shops**: Top 6 shops scoring ≥60 for local_explorer persona
- **Areas**: Old City, Nimman (popular, accessible areas)
- **Price**: $ to $$ (accessible pricing)
- **Items**: 2 items per shop, preferring signature dishes (score ≥70)

### Variations
The campaign generates **4 variations** per ad/landing:

1. **headline_focus** - Headline-driven messaging
2. **cta_style** - Call-to-action emphasis
3. **social_proof** - Review/testimonial focus
4. **benefit_highlight** - Benefit-focused copy

### Templates
- **Ads**: 6 templates (3 shop + 3 item variations)
- **Landing Pages**: 3 templates (different layouts)

## Running the Demo

### 1. Generate Campaigns with Harness

```bash
cd d:\noodle_hunter

# Generate with harness validation and ranking
python -m src.pipeline.generate_campaigns ^
  --config configs/site.yaml ^
  --campaigns configs/campaigns.yaml ^
  --out output_demo ^
  --use-harness
```

### 2. View Generated Content

Generated files will be in:
```
output_demo/campaigns/rhythm_persuasion_demo/
├── ads/
│   ├── ad_000_headline_focus_shop_*.html
│   ├── ad_001_cta_style_shop_*.html
│   ├── ad_002_social_proof_shop_*.html
│   ├── ad_003_benefit_highlight_item_*.html
│   └── ...
└── landing/
    ├── landing_000_headline_focus.html
    ├── landing_001_cta_style.html
    ├── landing_002_social_proof.html
    └── landing_003_benefit_highlight.html
```

### 3. Validate Rhythm & Persuasion

```bash
# Test rhythm metrics on generated content
python test_rhythm_on_generated_content.py

# Check rhythm improvement
python test_rhythm_improvement_comparison.py

# Full integration test
python test_rhythm_integration.py
```

## What to Look For

### Rhythm Indicators

✅ **Varied Sentence Lengths**
- Look for descriptions with both short and long sentences
- Example: "Authentic preparation. The rich, complex broth develops overnight with traditional methods that honor local culinary heritage."

✅ **Punctuation Diversity**
- Mix of periods, commas, dashes, semicolons
- Example: "Traditional style — slow-cooked broth; aromatic spices."

✅ **Natural Cadence**
- Rhythm flows naturally, not monotonous
- Multiple sentence structures

### Persuasion Indicators

✅ **Balanced Urgency**
- Not overly aggressive (<30% urgency markers)
- Appropriate use of urgency for local_explorer persona

✅ **Social Proof**
- Reviews and ratings displayed
- Testimonials where appropriate

✅ **Benefit-Focused**
- Clear value propositions
- Persona-appropriate language (local_explorer prefers "authentic", "traditional", etc.)

## Expected Outputs

### Shop Ads
- Multiple headline variations
- Rhythm-aware shop descriptions (front, interior, kitchen, ingredients)
- CTA variations
- Social proof elements

### Item Ads
- Signature dish descriptions with rhythm variation
- Enhanced menu item descriptions (multi-sentence)
- Shop context integration
- Price and area information

### Landing Pages
- Curated shop/item lists
- Rhythm-aware descriptions throughout
- Multiple layout variations
- SEO-optimized structure

## Metrics to Check

### Rhythm Metrics (from harness/validation)
- **Sentence Length Variance**: Should be ≥0.28 average
- **Punctuation Diversity**: Should be ≥0.5 average
- **Rhythm Warnings**: Should be minimal (<5% of content)

### Persuasion Metrics
- **Urgency Ratio**: Should be <30% of words
- **Social Proof Elements**: Present in social_proof variations
- **Persona Alignment**: Language matches local_explorer preferences

## Troubleshooting

### No Shops Selected
- Check shop scores for local_explorer persona
- Adjust `min_score` in campaign config (try 50.0 if needed)
- Verify areas match generated shops

### No Items Selected
- Ensure shops have signature dishes
- Lower `min_item_score` if needed (try 65.0)
- Check that `prefer_signature: true` isn't too restrictive

### Low Rhythm Metrics
- Verify policy bundle has rhythm thresholds configured
- Check that descriptions are multi-sentence (required for rhythm measurement)
- Ensure rhythm-aware generation is enabled (default)

## Next Steps

After reviewing the demo campaign:

1. **Adjust Thresholds**: Modify `configs/policy_bundle_v1.yaml` rhythm/persuasion thresholds
2. **Test Variations**: Compare different variation types side-by-side
3. **Analyze Winners**: Check which variations score highest in harness
4. **Create Custom Campaigns**: Use this as a template for your own campaigns

## Files Modified/Created

- `configs/campaigns.yaml` - Added rhythm_persuasion_demo campaign
- `DEMO_CAMPAIGN_GUIDE.md` - This guide
