# CFG SEO MVP (Synthetic)

This repo is a **persona-driven SEO content factory** powered by:
- YAML configs (personas, keywords, traits, rules)
- deterministic scoring (no AI required)
- Jinja templates
- a static site generator pipeline (synthetic data for MVP)

## Quickstart

```bash
# Setup (one-time)
python make.py install
# Or manually:
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Generate synthetic shops + build pages
python make.py generate
# Or manually:
python -m src.pipeline.generate_pages --config configs/site.yaml --out output

# Run quality gates
python make.py quality
# Or manually:
python -m src.quality.run_all --in output --manifest output/page_manifest.json
```

### Development Commands

Use `python make.py <command>` for common tasks (cross-platform, works on Windows/Linux/Mac):

- `python make.py install` - Setup virtual environment and install dependencies
- `python make.py test` - Run all tests
- `python make.py generate` - Generate pages
- `python make.py quality` - Run quality gates
- `python make.py validate` - Validate project configs
- `python make.py clean` - Remove output directories and caches
- `python make.py dev` - Quick workflow (generate + quality)
- `python make.py help` - Show all available commands

> **Note**: On Linux/Mac, you can also use `make <command>` if you prefer. The `make.py` script works on all platforms.

## What you get
- `output/` static HTML pages
- `output/page_manifest.json` (persona, keyword, template, entities)
- `output/sitemap.xml`

> MVP data is synthetic only. No real business names/addresses.

See `docs/STAGES.md` for stage gates.
