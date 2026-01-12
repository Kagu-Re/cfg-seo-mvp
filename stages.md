Stage 0 — Persona keyword system

Purpose: lock how keywords relate to personas so generation is deterministic.

Deliverables

personas.yaml (predefined personas)

keyword_map.yaml per persona:

Primary intents (e.g., “pet-friendly noodles”, “quiet lunch”, “post-gym meal”)

Modifiers (area, price band, time-of-day, diet constraints)

Synonyms / language variants (EN + TH later)

“keyword injection rules” (where keywords are allowed to appear)

Win conditions

Each persona has:

20–50 primary keywords

100–300 long-tail combinations (generated via modifiers)

Given a persona, you can generate a keyword manifest with zero manual edits.

(And you explicitly avoid stuffing—Google calls excessive repetition “keyword stuffing” and flags it as spam. )

Stage 1 — Entity & trait canon

Purpose: make the dataset renderable and rankable.

Deliverables

traits.yaml (trait dictionary, 0–100 scale, direction “good/bad”)

entity_schema.json (shop, content piece, persona)

“claims policy”:

if confidence < X → don’t assert, only hint or ask to verify

Win conditions

100% of traits used in templates are present in the dictionary (no hidden fields).

Any entity can be validated by a JSON schema check (pass/fail).

Stage 2 — Templates (Jinja) for content types

Purpose: content becomes “templated artifacts”, not hand-written pages.

Deliverables (Jinja)

hub_page template (persona + city + intent)

list_page template (“Top 12 quiet noodle shops in X”)

entity_page template (one shop detail page)

faq_block macro (People Also Ask style Q/A)

internal_links macro (contextual links)

Win conditions

Templates compile with 0 missing variables.

You can render 50 pages with placeholder data and:

consistent headings

clean structure

no empty sections

SEO sanity checks baked in:

no reliance on meta keywords (Google says it doesn’t use them).

Stage 3 — Synthetic data generator (Canon → Fuzzy)

Purpose: produce enough fake-but-plausible shops + fuzzy traits to stress-test ranking.

Deliverables

seed_shops.json (e.g., 200–500 fictional shops)

fuzzy_init.json (starting estimates with confidence 0.1–0.6)

report_simulator.py (optional) to generate field reports + update confidence

Win conditions

Dataset distribution looks realistic:

not all “medium”

areas + price bands varied

At least 80% of pages can pull 8+ non-null traits (rest handled by claims policy).

Stage 4 — Content generator pipeline (keyword → page)

Purpose: the “SEO factory” that outputs pages from persona keywords + entities.

Pipeline

select persona

select keyword (from keyword_map)

select entities (ranked by persona weights)

render page via Jinja

add internal links + breadcrumbs

output HTML/MD + a page manifest

Deliverables

page_manifest.csv/json (url, persona, keyword, entities used, template used)

generated pages (static files is fine for MVP)

internal linking rules

Win conditions (your current MVP success criteria)

Generate N pages (pick a number like 200) with:

keyword present in Title/H1 (exact or close variant)

2–5 related terms used naturally (from persona keyword set)

“claims policy” respected (no high-confidence language when confidence is low)

Pages are unique:

< 5% near-duplicates by similarity check (simhash / shingle match)

Google’s positioning on AI content is basically: quality matters more than “how it’s produced.”
So your generator should optimize for “helpful page”, not keyword density.

Stage 5 — SEO-ready structure (crawl + index mechanics)

Purpose: make the site technically shippable, even if content is synthetic.

Deliverables

crawlable internal links (no JS-only traps)

sitemap.xml + robots rules

consistent URL structure:

/city/chiang-mai/noodles/quiet-lunch/

/city/chiang-mai/noodles/shop/ns-0123/

Win conditions

Every generated page is reachable within ≤ 3 clicks from a hub.

Sitemap includes 100% of URLs and validates (Google has a clear sitemap build/submit spec).

Links are crawlable (Google’s link best practices).

Stage 6 — Quality gates (people-first, not spam)

Purpose: prevent “thin SEO pages” from being mass-produced.

Deliverables

page lint checks:

keyword stuffing detector

minimum unique info per page (e.g., 6 unique facts / traits / tips)

“experience signals” placeholders (operator notes, verification date)

Win conditions

< 2% pages fail lint.

Every page has:

a clear purpose

unique guidance

avoids repetitive phrasing (aligns with people-first guidance).

Stage 7 — Transition plan from synthetic → real SEO moat

Purpose: your MVP proves the factory; real moat comes from verified field reports + local insight.

Deliverables

replace synthetic entities with real ones (import pipeline)

keep the same templates + ranking

user reports increase confidence and improve copy safely (claims policy)

Win conditions

You can swap data source without changing templates.

Confidence improves over time, and pages get better (not just “more pages”).

What I’d lock as the MVP “Definition of Done”

If you want one hard DoD:

200 persona-keyword pages generated

3 templates (hub + list + entity)

keyword injection passes

no stuffing

sitemap + internal linking working

manifest created for every page