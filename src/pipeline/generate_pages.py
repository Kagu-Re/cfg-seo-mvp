from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, Any, List
import typer

from src.config.loader import load_yaml
from src.schema.models import Persona, TraitDef
from src.synth.generate import generate_shops
from src.render.env import make_env
from src.render.helpers import build_shop_view
from src.render.signature_description import generate_signature_dish_description
from src.pipeline.keywords import build_keyword_manifest
from src.pipeline.keyword_matching import find_best_keyword_for_shop
from src.seo.urls import slugify, home_url, persona_hub_url, keyword_page_url, shop_detail_url
from src.seo.sitemap import build_sitemap
from src.pipeline.manifest import write_manifest

app = typer.Typer(add_completion=False)

def _load_trait_defs(cfg: Dict[str, Any]) -> Dict[str, TraitDef]:
    out = {}
    for t in cfg.get("traits", []):
        td = TraitDef(**t)
        out[td.id] = td
    return out

def _load_personas(cfg: Dict[str, Any]) -> List[Persona]:
    return [Persona(**p) for p in cfg.get("personas", [])]


def _tip_for_keyword(keyword: str, areas: List[str]) -> str:
    tips = [
        "If it’s your first time, point at the menu and say: ‘no spice, please’.",
        "Cashless is common but not universal—carry small cash as backup.",
        "Late lunch tends to be calmer than peak noon rush.",
        "If you want fast service, order the shop’s ‘default bowl’ first.",
        "If you’re sensitive, ask for ‘light broth’ and skip extra chili.",
    ]
    # deterministic pick based on keyword hash
    h = sum(ord(c) for c in keyword) % len(tips)
    # add tiny area variation if present
    area_hit = next((a for a in areas if a.lower() in keyword.lower()), None)
    if area_hit:
        return f"{tips[h]} (Area focus: {area_hit})"
    return tips[h]

def _area_from_keyword(keyword: str, areas: List[str]) -> str | None:
    kw = keyword.lower()
    for a in areas:
        if a.lower() in kw:
            return a
    return None


@app.command()
def main(config: str = typer.Option("configs/site.yaml", "--config"),
         out: str = typer.Option("output", "--out")):
    site_cfg = load_yaml(config)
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
        # Initialize Ollama client with config
        from src.ai.ollama_client import OllamaClient
        ollama_model = ai_config.get("model", "llama3")
        ollama_base_url = ai_config.get("base_url", "http://localhost:11434")
        client = OllamaClient(base_url=ollama_base_url, model=ollama_model)
        # Test connection
        try:
            if not client.is_available():
                print("Warning: Ollama not available, falling back to template descriptions")
                use_ai = False
        except Exception:
            print("Warning: Ollama connection failed, falling back to template descriptions")
            use_ai = False
    else:
        client = None

    city = site_cfg["site"]["city"]
    areas = site_cfg["generation"]["areas"]
    seed = site_cfg["site"]["seed"]
    shops_count = int(site_cfg["generation"]["shops_count"])
    pages_target = int(site_cfg["generation"]["pages_target"])
    top_k = int(site_cfg["generation"]["top_k_per_page"])

    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) generate synthetic shops
    shops = generate_shops(city=city, areas=areas, n=shops_count, seed=seed)

    # 2) Jinja env
    env = make_env(site_cfg["paths"]["templates_dir"])

    # 3) render home
    home_t = env.get_template("pages/home.html")
    # build persona hub links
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

    # 4) per persona: keyword pages + shop detail pages
    # Only generate detail pages for first N shops, so keyword pages should only link to those
    shops_with_details = shops[: min(40, len(shops))]
    shops_with_detail_ids = {s.place_id for s in shops_with_details}
    
    for persona in personas:
        # persona hub
        hub_t = env.get_template("pages/persona_hub.html")
        primary_kw = persona.keyword_theme.get("primary", [])
        manifest = build_keyword_manifest(primary_kw, keyword_map)
        # choose subset to hit pages_target across personas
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

        # keyword pages
        feed_t = env.get_template("feeds/noodle_feed.html")
        for kw in manifest:
            kw_slug = slugify(kw)
            # rank shops for persona, bias by area intent if present
            # Only include shops that have detail pages generated
            area_hint = _area_from_keyword(kw, areas)
            shop_views = []
            for s in shops_with_details:  # Only use shops that will have detail pages
                v = build_shop_view(s, persona, trait_defs, keyword=kw, use_ai=use_ai)
                if area_hint and s.area == area_hint:
                    v["persona_score"] = min(100.0, v["persona_score"] + 12.0)
                v["href"] = shop_detail_url(persona.id, s.place_id)
                v["area"] = s.area
                shop_views.append(v)
            shop_views.sort(key=lambda x: x["persona_score"], reverse=True)
            # prefer matching area shops, then fill
            if area_hint:
                preferred = [sv for sv in shop_views if sv.get("area") == area_hint]
                others = [sv for sv in shop_views if sv.get("area") != area_hint]
                top_shops = (preferred + others)[:top_k]
            else:
                top_shops = shop_views[:top_k]

            internal_links = [{"href": keyword_page_url(persona.id, slugify(x)), "text": x} for x in manifest if x != kw][:8]

            page_ctx = {
                "title": f"{kw} — {city} ({persona.title})",
                "h1": kw,
                "generated_at": "2026-01-12",
                "primary_keyword": kw,
                "tip": _tip_for_keyword(kw, areas),
            }
            html = feed_t.render(
                site=site_cfg["site"],
                persona=persona.model_dump(),
                page=page_ctx,
                labels=claims_cfg.get("labels", {}),
                urls={"home": home_url(), "persona_hub": persona_hub_url(persona.id)},
                shops=top_shops,
                internal_links=internal_links,
            )
            out_path = out_dir / "personas" / persona.id / kw_slug / "index.html"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(html, encoding="utf-8")
            rel_out = str(Path("personas") / persona.id / kw_slug / "index.html")
            pages_manifest.append({
                "persona_id": persona.id,
                "primary_keyword": kw,
                "template": "feeds/noodle_feed.html",
                "output_path": rel_out,
            })
            sitemap_paths.append(str(Path("/") / rel_out))

        # shop detail pages (for top N only in MVP)
        detail_t = env.get_template("pages/shop_detail.html")
        # build keyword links for this persona (for shop detail navigation)
        related_keywords_links = [{"href": keyword_page_url(persona.id, slugify(k)), "text": k} for k in manifest[:8]]
        
        for s in shops_with_details:
            # Find best matching keyword for this shop for AI enhancement
            shop_keyword = find_best_keyword_for_shop(s, manifest, areas)
            
            v = build_shop_view(s, persona, trait_defs, keyword=shop_keyword, use_ai=use_ai)
            v["href"] = shop_detail_url(persona.id, s.place_id)
            # chips for detail: all known traits, capped
            chips = []
            for tid, est in s.traits.items():
                if est.value is None:
                    continue
                td = trait_defs.get(tid)
                if not td:
                    continue
                chips.append({"label": td.label, "value": est.value, "confidence": est.confidence})
            chips = chips[:12]
            
            # Enhance menu item descriptions with AI if enabled (with keyword context)
            menu_items = [item.model_dump() for item in s.menu]
            if use_ai:
                try:
                    from src.ai.description_enhancer import enhance_menu_item_description_ai
                    from src.schema.models import MenuItem
                    for item_dict in menu_items:
                        # Create MenuItem object for enhancement
                        item_obj = MenuItem(**item_dict)
                        enhanced_desc = enhance_menu_item_description_ai(
                            item_obj,
                            keyword=shop_keyword,  # Use best matching keyword
                            persona=persona,
                            fallback_description=item_dict.get("description")
                        )
                        item_dict["description"] = enhanced_desc
                except Exception:
                    # Fall back to original descriptions on error
                    pass
            
            # Enhance shop descriptions with AI if enabled (with keyword context)
            shop_descriptions = s.descriptions
            if use_ai:
                try:
                    from src.ai.description_enhancer import enhance_shop_descriptions_ai
                    shop_descriptions = enhance_shop_descriptions_ai(
                        s,
                        persona,
                        keyword=shop_keyword,  # Use best matching keyword
                        fallback_descriptions=s.descriptions
                    )
                except Exception:
                    # Fall back to original descriptions on error
                    pass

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
                },
                related_keywords=related_keywords_links,
            )
            out_path = out_dir / "personas" / persona.id / "shops" / f"{s.place_id.lower()}.html"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(html, encoding="utf-8")
            sitemap_paths.append(str(Path("/") / str(Path("personas") / persona.id / "shops" / f"{s.place_id.lower()}.html")))

    # sitemap + manifest
    base_url = site_cfg["site"]["base_url"]
    sitemap_xml = build_sitemap(base_url, sitemap_paths)
    (out_dir / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    write_manifest(out_dir / "page_manifest.json", pages_manifest, quality=site_cfg.get("quality", {}))

    typer.echo(f"Built {len(pages_manifest)} keyword pages into {out_dir}")

if __name__ == "__main__":
    app()
