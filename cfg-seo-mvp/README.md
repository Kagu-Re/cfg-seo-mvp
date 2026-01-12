# CFG SEO MVP (Synthetic)

This repo is a **persona-driven SEO content factory** powered by:
- YAML configs (personas, keywords, traits, rules)
- deterministic scoring (no AI required)
- Jinja templates
- a static site generator pipeline (synthetic data for MVP)

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Generate synthetic shops + build pages
python -m src.pipeline.generate_pages --config configs/site.yaml --out output

# Run quality gates
python -m src.quality.run_all --in output --manifest output/page_manifest.json
```

## What you get
- `output/` static HTML pages
- `output/page_manifest.json` (persona, keyword, template, entities)
- `output/sitemap.xml`

> MVP data is synthetic only. No real business names/addresses.

See `docs/STAGES.md` for stage gates.
