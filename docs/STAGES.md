# Stages & Win Conditions

This MVP is a **synthetic SEO content generator**. Stage gates are enforced by `.cursorrules`.

## Stage 0 — Persona keyword system
Win:
- Each persona produces 100+ long-tail keyword combos via `src/pipeline/keywords.py`.

## Stage 1 — Canon + trait schema
Win:
- Schema validation passes for all generated shops + content pieces.

## Stage 2 — Templates
Win:
- Render 50 pages with no missing vars and no empty required sections.

## Stage 3 — Synthetic generator
Win:
- 200+ fictional shops; 20–40% trait values unknown; distributions varied.

## Stage 4 — Content pipeline
Win:
- Generate target pages + `output/page_manifest.json`.

## Stage 5 — SEO structure
Win:
- Valid sitemap; crawlable internal links.

## Stage 6 — Quality gates
Win:
- <2% pages fail lint; <5% near duplicates; claims policy respected.

Commands:
- Build: `python -m src.pipeline.generate_pages --config configs/site.yaml --out output`
- Lint: `python -m src.quality.run_all --in output --manifest output/page_manifest.json`
