"""
Generate pages with progress tracking and status feedback.
"""
from __future__ import annotations
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.loader import load_yaml
from src.schema.models import Persona, TraitDef
from src.synth.generate import generate_shops
from src.synth.user_generator import generate_users
from src.synth.review_generator import generate_reviews_for_shop, generate_reviews_for_menu_item
from src.render.env import make_env
from src.render.helpers import build_shop_view
from src.render.signature_description import generate_signature_dish_description
from src.pipeline.keywords import build_keyword_manifest
from src.pipeline.keyword_matching import find_best_keyword_for_shop
from src.seo.urls import slugify, home_url, persona_hub_url, keyword_page_url, shop_detail_url
from src.seo.sitemap import build_sitemap
from src.pipeline.manifest import write_manifest
from src.ai.ollama_client import OllamaClient
from src.ai.generation_stats import get_stats, reset_stats
from src.ai.description_enhancer import enhance_menu_item_description_ai, enhance_shop_descriptions_ai, enhance_shop_highlights_ai
from src.ai.progress_tracker import ProgressTracker
from src.schema.models import MenuItem
from typing import Dict, Any, List
from random import Random
import typer

app = typer.Typer(add_completion=False)


def _load_trait_defs(cfg: Dict[str, Any]) -> Dict[str, TraitDef]:
    out = {}
    for t in cfg.get("traits", []):
        td = TraitDef(**t)
        out[td.id] = td
    return out


def _load_personas(cfg: Dict[str, Any]) -> List[Persona]:
    out = []
    for p in cfg.get("personas", []):
        out.append(Persona(**p))
    return out


def _area_from_keyword(keyword: str, areas: List[str]) -> str | None:
    kw = keyword.lower()
    for a in areas:
        if a.lower() in kw:
            return a
    return None


@app.command()
def main(
    config: str = typer.Option("configs/site.yaml", "--config"),
    out: str = typer.Option("output", "--out")
):
    """Generate pages with progress tracking."""
    site_cfg = load_yaml(config)
    traits_cfg = load_yaml("configs/traits.yaml")
    personas_cfg = load_yaml("configs/personas.yaml")
    keyword_map = load_yaml("configs/keyword_map.yaml")
    claims_cfg = load_yaml("configs/claims_policy.yaml")

    trait_defs = _load_trait_defs(traits_cfg)
    personas = _load_personas(personas_cfg)
    
    # AI configuration
    ai_config = site_cfg.get("ai", {})
    use_ai = ai_config.get("enabled", False) and ai_config.get("model")
    if use_ai:
        ollama_model = ai_config.get("model", "llama3")
        ollama_base_url = ai_config.get("base_url", "http://localhost:11434")
        ollama_timeout = ai_config.get("timeout", 120)
        client = OllamaClient(base_url=ollama_base_url, model=ollama_model, timeout=ollama_timeout)
        
        reset_stats()
        try:
            if not client.is_available():
                print("[!] Warning: Ollama not available, falling back to template descriptions")
                use_ai = False
        except Exception:
            print("[!] Warning: Ollama connection failed, falling back to template descriptions")
            use_ai = False
    
    city = site_cfg["site"]["city"]
    areas = site_cfg["generation"]["areas"]
    seed = site_cfg["site"]["seed"]
    shops_count = int(site_cfg["generation"]["shops_count"])
    pages_target = int(site_cfg["generation"]["pages_target"])
    top_k = int(site_cfg["generation"]["top_k_per_page"])
    users_count = int(site_cfg["generation"].get("users_count", 150))
    reviews_per_shop = int(site_cfg["generation"].get("reviews_per_shop", 5))
    reviews_per_menu_item = int(site_cfg["generation"].get("reviews_per_menu_item", 2))

    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[*] Generating synthetic shops...")
    shops = generate_shops(city=city, areas=areas, n=shops_count, seed=seed)
    print(f"[OK] Generated {len(shops)} shops")

    shops_with_details = shops[: min(40, len(shops))]
    shops_with_detail_ids = {s.place_id for s in shops_with_details}
    
    print("[*] Generating users and reviews...")
    rng = Random(seed + 1000)
    all_menu_items = []
    for shop in shops:
        all_menu_items.extend(shop.menu)
    
    users = generate_users(n=users_count, seed=seed + 1000, shops=shops, menu_items=all_menu_items, base_date="2026-01-12")
    print(f"[OK] Generated {len(users)} users")
    
    shop_reviews_map: Dict[str, List] = {}
    menu_item_reviews_map: Dict[str, List] = {}
    
    for shop in shops_with_details:
        shop_reviews = generate_reviews_for_shop(rng, shop, users, num_reviews=reviews_per_shop, base_date="2026-01-12")
        shop_reviews_map[shop.place_id] = shop_reviews
        if shop.signature_dish:
            signature_item = next((item for item in shop.menu if item.name == shop.signature_dish), None)
            if signature_item:
                item_reviews = generate_reviews_for_menu_item(rng, signature_item, shop, users, num_reviews=reviews_per_menu_item, base_date="2026-01-12")
                menu_item_reviews_map[signature_item.id] = item_reviews
    print(f"[OK] Generated reviews for {len(shop_reviews_map)} shops")

    env = make_env(site_cfg["paths"]["templates_dir"])

    # Render home
    home_t = env.get_template("pages/home.html")
    persona_links = [{"title": p.title, "tagline": p.tagline, "href": persona_hub_url(p.id)} for p in personas]
    html = home_t.render(
        site=site_cfg["site"],
        persona={"title":"Home", "tagline":"Pick a persona to explore."},
        page={"title": f"{site_cfg['site']['name']} — Home", "h1": site_cfg["site"]["name"], "generated_at":"2026-01-12", "primary_keyword":""},
        urls={"home": home_url(), "persona_hub": home_url()},
        personas=persona_links,
    )
    (out_dir / "index.html").write_text(html, encoding="utf-8")

    pages_manifest: List[Dict[str, Any]] = []
    sitemap_paths = ["/index.html"]

    # Count total enhancement jobs for progress tracking
    if use_ai:
        total_menu_items = sum(len(s.menu) for s in shops_with_details)
        total_shops_for_highlights = len(shops_with_details) * len(personas)  # Highlights per persona
        total_shops_for_descriptions = len(shops_with_details) * len(personas)  # Descriptions per persona
        total_jobs = total_menu_items + total_shops_for_highlights + total_shops_for_descriptions
        
        menu_tracker = ProgressTracker(total_menu_items, "Menu items")
        highlight_tracker = ProgressTracker(total_shops_for_highlights, "Shop highlights")
        desc_tracker = ProgressTracker(total_shops_for_descriptions, "Shop descriptions")
    else:
        menu_tracker = None
        highlight_tracker = None
        desc_tracker = None

    for persona in personas:
        hub_t = env.get_template("pages/persona_hub.html")
        primary_kw = persona.keyword_theme.get("primary", [])
        manifest = build_keyword_manifest(primary_kw, keyword_map)
        per_persona_pages = max(10, pages_target // max(len(personas), 1))
        manifest = manifest[:per_persona_pages]

        hub_items = [{"href": keyword_page_url(persona.id, slugify(k)), "text": k} for k in manifest]
        hub_html = hub_t.render(
            site=site_cfg["site"],
            persona=persona.model_dump(),
            page={"title": f"{persona.title} — hub", "h1": persona.title, "generated_at":"2026-01-12", "primary_keyword":""},
            urls={"home": home_url(), "persona_hub": persona_hub_url(persona.id)},
            pages=hub_items,
        )
        hub_path = out_dir / "personas" / persona.id / "index.html"
        hub_path.parent.mkdir(parents=True, exist_ok=True)
        hub_path.write_text(hub_html, encoding="utf-8")
        sitemap_paths.append(str(Path("/personas") / persona.id / "index.html"))

        feed_t = env.get_template("feeds/noodle_feed.html")
        for kw in manifest:
            kw_slug = slugify(kw)
            area_hint = _area_from_keyword(kw, areas)
            shop_views = []
            for s in shops_with_details:
                v = build_shop_view(s, persona, trait_defs, keyword=kw, use_ai=use_ai)
                if area_hint and s.area == area_hint:
                    v["persona_score"] = min(100.0, v["persona_score"] + 12.0)
                v["href"] = shop_detail_url(persona.id, s.place_id)
                v["area"] = s.area
                shop_views.append(v)
            shop_views.sort(key=lambda x: x["persona_score"], reverse=True)
            if area_hint:
                preferred = [sv for sv in shop_views if sv.get("area") == area_hint]
                others = [sv for sv in shop_views if sv.get("area") != area_hint]
                top_shops = (preferred + others)[:top_k]
            else:
                top_shops = shop_views[:top_k]
            
            page_ctx = {
                "title": f"{kw} — {persona.title}",
                "h1": kw,
                "generated_at": "2026-01-12",
                "primary_keyword": kw,
                "tip": f"If you want fast service, order the shop's 'default bowl' first. (Area focus: {area_hint or 'Any'})"
            }
            html = feed_t.render(
                site=site_cfg["site"],
                persona=persona.model_dump(),
                page=page_ctx,
                labels=claims_cfg.get("labels", {}),
                shops=top_shops,
                urls={"home": home_url(), "persona_hub": persona_hub_url(persona.id)},
                internal_links=[{"href": keyword_page_url(persona.id, slugify(k)), "text": k} for k in manifest if k != kw]
            )
            feed_path = out_dir / "personas" / persona.id / kw_slug / "index.html"
            feed_path.parent.mkdir(parents=True, exist_ok=True)
            feed_path.write_text(html, encoding="utf-8")
            pages_manifest.append({"type": "keyword_page", "persona": persona.id, "keyword": kw, "path": str(Path("/personas") / persona.id / kw_slug / "index.html")})
            sitemap_paths.append(str(Path("/personas") / persona.id / kw_slug / "index.html"))

        detail_t = env.get_template("pages/shop_detail.html")
        for s in shops_with_details:
            shop_keyword = find_best_keyword_for_shop(s, [kw for kw in manifest], areas)
            
            v = build_shop_view(s, persona, trait_defs, keyword=shop_keyword, use_ai=use_ai)
            v["href"] = shop_detail_url(persona.id, s.place_id)
            chips = []
            for tid, est in s.traits.items():
                if est.value is None:
                    continue
                td = trait_defs.get(tid)
                if not td:
                    continue
                chips.append({"label": td.label, "value": est.value, "confidence": est.confidence})
            chips = chips[:12]
            
            menu_items = [item.model_dump() for item in s.menu]
            if use_ai:
                try:
                    for item_dict in menu_items:
                        item_obj = MenuItem(**item_dict)
                        enhanced_desc = enhance_menu_item_description_ai(
                            item_obj,
                            keyword=shop_keyword,
                            persona=persona,
                            fallback_description=item_dict.get("description")
                        )
                        item_dict["description"] = enhanced_desc
                        if menu_tracker:
                            menu_tracker.update(1, status=f"{s.name[:20]}")
                except Exception:
                    pass
            
            shop_descriptions = s.descriptions
            if use_ai:
                try:
                    shop_descriptions = enhance_shop_descriptions_ai(
                        s,
                        persona,
                        keyword=shop_keyword,
                        fallback_descriptions=s.descriptions
                    )
                    if desc_tracker:
                        desc_tracker.update(1, status=f"{s.name[:20]}")
                except Exception:
                    pass

            shop_reviews = shop_reviews_map.get(s.place_id, [])
            shop_reviews_data = [r.model_dump() for r in shop_reviews]
            
            menu_item_reviews_data = {}
            if s.signature_dish:
                signature_item = next((item for item in s.menu if item.name == s.signature_dish), None)
                if signature_item and signature_item.id in menu_item_reviews_map:
                    menu_item_reviews_data[signature_item.id] = [r.model_dump() for r in menu_item_reviews_map[signature_item.id]]

            html = detail_t.render(
                site=site_cfg["site"],
                persona=persona.model_dump(),
                page={"title": f"{s.name} — {persona.title}", "h1": s.name, "generated_at":"2026-01-12", "primary_keyword":shop_keyword or ""},
                urls={"home": home_url(), "persona_hub": persona_hub_url(persona.id)},
                labels=claims_cfg.get("labels", {}),
                shop={
                    "name": s.name,
                    "area": s.area,
                    "price_band": s.price_band,
                    "truth_notes": s.truth_notes,
                    "chips": chips,
                    "menu": menu_items,
                    "signature_dish": s.signature_dish,
                    "signature_dish_description": generate_signature_dish_description(persona) if s.signature_dish else None,
                    "descriptions": shop_descriptions,
                    "reviews": shop_reviews_data,
                },
                menu_item_reviews=menu_item_reviews_data,
                related_keywords=[{"href": keyword_page_url(persona.id, slugify(k)), "text": k} for k in manifest if k != shop_keyword][:8],
            )
            out_path = out_dir / "personas" / persona.id / "shops" / f"{s.place_id.lower()}.html"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(html, encoding="utf-8")
            pages_manifest.append({"type": "shop_detail", "persona": persona.id, "shop_id": s.place_id, "path": str(Path("/personas") / persona.id / "shops" / f"{s.place_id.lower()}.html")})
            sitemap_paths.append(str(Path("/") / str(Path("personas") / persona.id / "shops" / f"{s.place_id.lower()}.html")))

    if menu_tracker:
        menu_tracker.finish()
    if highlight_tracker:
        highlight_tracker.finish()
    if desc_tracker:
        desc_tracker.finish()

    base_url = site_cfg["site"]["base_url"]
    sitemap_xml = build_sitemap(base_url, sitemap_paths)
    (out_dir / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    write_manifest(out_dir / "page_manifest.json", pages_manifest, quality=site_cfg.get("quality", {}))

    print(f"\n[OK] Built {len(pages_manifest)} keyword pages into {out_dir}")
    
    if use_ai:
        stats = get_stats()
        summary = stats.get_summary()
        if summary:
            print("\n" + "="*60)
            print("AI GENERATION COMPLETENESS REPORT")
            print("="*60)
            for category, data in sorted(summary.items()):
                print(f"\n{category.upper().replace('_', ' ')}:")
                print(f"  Total: {data['total']}")
                print(f"  AI-generated: {data['ai']} ({data['ai_percent']:.1f}%)")
                print(f"  Fallback: {data['fallback']} ({data['fallback_percent']:.1f}%)")
                if data['error'] > 0:
                    print(f"  Errors: {data['error']} ({data['error_percent']:.1f}%)")
            print("\n" + "="*60)


if __name__ == "__main__":
    app()
