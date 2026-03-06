# Portfolio Push Guide (Core Files Only)

Use this when you want to publish a **clean portfolio commit** that shows only the core architecture and implementation.

## Goal

Include only:
- source code
- configs
- templates
- tests
- essential docs
- setup files

Exclude noisy/generated/work-in-progress artifacts.

---

## 1) Create a portfolio branch

```bash
git checkout -b portfolio/core-showcase
```

---

## 2) Clear staging area

```bash
git restore --staged .
```

---

## 3) Stage only core files/folders

```bash
git add README.md .gitignore requirements.txt make.py pytest.ini
git add src/ configs/ templates/ tests/
git add docs/STAGES.md docs/CONFIGS.md docs/QUALITY_GATES.md docs/DATA_SOURCES.md docs/PORTFOLIO_PUSH.md
```

`configs/` means the **entire config set** (all YAMLs), including new files such as concept/policy/relations bundles.

Optional (if you want these in portfolio repo too):

```bash
git add Makefile
```

---

## 4) Verify staged files (important)

```bash
git diff --cached --name-only
```

If you see unwanted files, unstage them:

```bash
git restore --staged <path>
```

---

## 5) Commit + push

```bash
git commit -m "chore: portfolio core cleanup and docs refresh"
git push -u origin portfolio/core-showcase
```

---

## Suggested portfolio PR title

`Portfolio: Core SEO MVP architecture (config + pipeline + templates + quality gates)`
