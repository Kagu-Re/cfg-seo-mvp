# Curated Feed Generator (CFG) — SEO Factory MVP

CFG is a **synthetic, persona-driven SEO content generator** that builds static pages from deterministic rules.

It is designed for repeatable testing and iteration with:
- config-first keyword and persona logic (`configs/*.yaml`)
- deterministic scoring/ranking (no LLM requirement)
- Jinja-based templates
- static output + sitemap + quality gates

> **Data policy:** MVP output is synthetic/demo only. Do not use real business names, real addresses, or real phone numbers.

---

## Repository Structure

```text
configs/    YAML configs (personas, traits, keyword maps, rules)
src/        Core application logic (pipeline, seo, quality, synth, render, schema)
templates/  Jinja templates
tests/      Pytest suite
docs/       Project docs (stages, quality gates, configs, data sources)
output/     Generated static site output (ignored in git)
```

---

## Quick Start

### 1) Install dependencies

```bash
python make.py install
```

Manual setup alternative:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 2) Generate pages

```bash
python make.py generate
```

Equivalent direct command:

```bash
python -m src.pipeline.generate_pages --config configs/site.yaml --out output
```

### 3) Run quality gates

```bash
python make.py quality
```

Equivalent direct command:

```bash
python -m src.quality.run_all --in output --manifest output/page_manifest.json
```

---

## Common Development Commands

```bash
python make.py help
python make.py test
python make.py test-coverage
python make.py validate
python make.py dev
python make.py full-test
python make.py clean -y
```

---

## Output Artifacts

After generation, you should see:
- `output/index.html`
- `output/page_manifest.json`
- `output/sitemap.xml`

These are generated artifacts and are ignored by `.gitignore`.

---

## GitHub Push Readiness

Before pushing:

1. Validate project and tests
   ```bash
   python make.py validate
   python make.py test
   ```
2. Ensure generated/local artifacts are not staged
   ```bash
   git status --short
   ```
3. If previously tracked generated files exist, untrack once:
   ```bash
   git rm -r --cached output output_* out_searchshot data/synth
   ```
4. Commit and push
   ```bash
   git add .
   git commit -m "chore: repo cleanup and README refresh"
   git push origin <your-branch>
   ```

### Portfolio mode (core files only)

If you want a clean portfolio commit that includes only the core system, use the core-only staging flow in:

- `docs/PORTFOLIO_PUSH.md`

---

## Documentation Map

- Stage gates: `docs/STAGES.md`
- Config reference: `docs/CONFIGS.md`
- Quality gates: `docs/QUALITY_GATES.md`
- Data source strategy: `docs/DATA_SOURCES.md`

---

## Notes

- Prefer `python make.py <command>` for cross-platform consistency.
- Keep keyword/persona/trait rules in config files; avoid hardcoding in Python modules.
- Keep new features additive and backward-compatible.
