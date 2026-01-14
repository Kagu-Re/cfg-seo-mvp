from __future__ import annotations
import json
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import typer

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

# Try to use enhanced CLI output
try:
    from src.cli.output import (
        print_success, print_error, print_warning, print_info,
        create_progress_bar, print_summary
    )
    CLI_ENHANCED = True
except ImportError:
    CLI_ENHANCED = False
    def print_success(msg): typer.echo(f"[OK] {msg}")
    def print_error(msg): typer.echo(f"[ERROR] {msg}")
    def print_warning(msg): typer.echo(f"[WARN] {msg}")
    def print_info(msg): typer.echo(f"[INFO] {msg}")
    def create_progress_bar(total, desc): return None
    def print_summary(stats): pass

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


def _build_page_context(
    title: str,
    h1: str,
    primary_keyword: str,
    city: str,
    persona: Optional[Dict[str, Any]] = None,
    shop: Optional[Dict[str, Any]] = None,
    shops: Optional[List[Dict[str, Any]]] = None,
    page_type: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Build page context dictionary with optional meta description and optimized title.
    
    Includes migration-safe meta description and title optimization with fallback.
    """
    # Optimize title (with fallback)
    optimized_title = title
    try:
        from src.seo.title_optimizer import optimize_title
        optimized_title = optimize_title(
            base_title=title,
            primary_keyword=primary_keyword,
            city=city,
            persona=persona,
            shop=shop,
            page_type=page_type,
        )
    except ImportError:
        # Fallback: title_optimizer module not available
        logging.warning("title_optimizer module not available, using original title")
    except Exception as e:
        # Fallback: optimization failed
        logging.warning(f"Title optimization failed: {e}, using original title")
    
    page_ctx = {
        "title": optimized_title,
        "h1": h1,
        "generated_at": "2026-01-12",
        "primary_keyword": primary_keyword,
    }
    
    # Try to generate meta description (with fallback)
    try:
        from src.seo.meta_generator import generate_meta_description, generate_unique_meta_description
        
        # Generate base meta description
        meta_desc = generate_meta_description(
            page=page_ctx,
            keyword=primary_keyword,
            persona=persona,
            city=city,
            shop=shop,
            shops=shops,
        )
        
        # Make it unique using page identifier
        unique_id = f"{title}_{h1}_{primary_keyword}"
        if shop:
            unique_id = shop.get("name", unique_id)
        elif shops:
            unique_id = f"{unique_id}_{len(shops)}"
        
        meta_desc = generate_unique_meta_description(meta_desc, unique_id)
        page_ctx["meta_description"] = meta_desc
        
    except ImportError:
        # Fallback: meta_generator module not available
        logging.warning("meta_generator module not available, skipping meta description generation")
        # page_ctx will not have meta_description (template handles this)
    except Exception as e:
        # Fallback: generation failed
        logging.warning(f"Meta description generation failed: {e}, using fallback")
        # page_ctx will not have meta_description (template handles this)
    
    return page_ctx


@app.command()
def main(
    config: str = typer.Option("configs/site.yaml", "--config", "-c", help="Path to site config file"),
    out: str = typer.Option("output", "--out", "-o", help="Output directory"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Quiet mode (suppress non-error output)"),
):
    """
    Generate static HTML pages from configs.
    
    This command generates a static website with persona-driven content, SEO optimization,
    and keyword-rich pages. It creates HTML pages, sitemap, and manifest files.
    
    Examples:
        # Generate pages with default settings
        python -m src.pipeline.generate_pages
        
        # Generate to a specific output directory
        python -m src.pipeline.generate_pages --out output_test
        
        # Generate with verbose output (see detailed progress)
        python -m src.pipeline.generate_pages --verbose
        
        # Generate quietly (minimal output)
        python -m src.pipeline.generate_pages --quiet
        
        # Use a custom config file
        python -m src.pipeline.generate_pages --config configs/custom_site.yaml
        
        # Combine options
        python -m src.pipeline.generate_pages --out output_prod --config configs/prod.yaml --verbose
    """
    site_cfg = load_yaml(config)
    traits_cfg = load_yaml("configs/traits.yaml")
    personas_cfg = load_yaml("configs/personas.yaml")
    keyword_map = load_yaml("configs/keyword_map.yaml")
    claims_cfg = load_yaml("configs/claims_policy.yaml")
    
    # Load new config-based description configs with validation
    phrase_templates = None
    sentence_patterns = None
    seo_chips = None
    try:
        from src.config.description_loaders import (
            load_phrase_templates, 
            load_sentence_patterns,
            load_seo_chips,
            validate_phrase_templates,
            validate_sentence_patterns,
            validate_seo_chips
        )
        phrase_templates = load_phrase_templates()
        sentence_patterns = load_sentence_patterns()
        seo_chips = load_seo_chips()
        
        # Validate configs if loaded
        if phrase_templates:
            if not validate_phrase_templates(phrase_templates):
                if not quiet:
                    print_warning("phrase_templates.yaml validation failed, using fallback")
                phrase_templates = None
        if sentence_patterns:
            if not validate_sentence_patterns(sentence_patterns):
                if not quiet:
                    print_warning("sentence_patterns.yaml validation failed, using fallback")
                sentence_patterns = None
        if seo_chips:
            if not validate_seo_chips(seo_chips):
                if not quiet:
                    print_warning("seo_chips.yaml validation failed, using fallback")
                seo_chips = None
    except Exception as e:
        if not quiet:
            print_warning(f"Could not load description configs: {e}")
            print_warning("Falling back to hardcoded description generation")
    
    # Check SEO feature flag
    use_keyword_weaving = site_cfg.get("seo", {}).get("use_keyword_weaving", True)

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
        ollama_timeout = ai_config.get("timeout", 60)
        client = OllamaClient(base_url=ollama_base_url, model=ollama_model, timeout=ollama_timeout)
        
        # Reset stats at the start
        from src.ai.generation_stats import reset_stats
        reset_stats()
        # Test connection
        try:
            if not client.is_available():
                if not quiet:
                    print_warning("Ollama not available, falling back to template descriptions")
                use_ai = False
        except Exception:
            if not quiet:
                print_warning("Ollama connection failed, falling back to template descriptions")
            use_ai = False
    else:
        client = None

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

    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Output directory: {out_dir}")
        else:
            typer.echo(f"Output directory: {out_dir}")

    # 1) generate synthetic shops
    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Generating {shops_count} shops...")
        else:
            typer.echo(f"Generating {shops_count} shops...")
    
    shop_gen_start = time.time()
    shops = generate_shops(
        city=city, 
        areas=areas, 
        n=shops_count, 
        seed=seed,
        phrase_templates=phrase_templates,
        sentence_patterns=sentence_patterns
    )
    
    # 1.5) generate synthetic users and reviews
    from random import Random
    rng = Random(seed + 1000)  # Different seed for users/reviews
    
    # Collect all menu items for user activity history
    all_menu_items = []
    for shop in shops:
        all_menu_items.extend(shop.menu)
    
    # Generate users
    if not quiet and verbose:
        if CLI_ENHANCED:
            print_info(f"Generating {users_count} users...")
        else:
            typer.echo(f"Generating {users_count} users...")
    
    users = generate_users(
        n=users_count,
        seed=seed + 1000,
        shops=shops,
        menu_items=all_menu_items,
        base_date="2026-01-12"
    )
    
    # Generate reviews for shops (only for shops with detail pages)
    shops_with_details = shops[: min(40, len(shops))]
    shops_with_detail_ids = {s.place_id for s in shops_with_details}
    shop_reviews_map: Dict[str, List] = {}  # shop.place_id -> List[Review]
    menu_item_reviews_map: Dict[str, List] = {}  # menu_item.id -> List[Review]
    
    # Generate reviews (will be enhanced per persona later if AI is enabled)
    for shop in shops_with_details:
        # Generate shop reviews (base reviews, will be enhanced per persona if AI enabled)
        shop_reviews = generate_reviews_for_shop(
            rng, shop, users, num_reviews=reviews_per_shop, base_date="2026-01-12"
        )
        shop_reviews_map[shop.place_id] = shop_reviews
        
        # Generate reviews for signature dish (if exists)
        if shop.signature_dish:
            signature_item = next((item for item in shop.menu if item.name == shop.signature_dish), None)
            if signature_item:
                item_reviews = generate_reviews_for_menu_item(
                    rng, signature_item, shop, users, num_reviews=reviews_per_menu_item, base_date="2026-01-12"
                )
                menu_item_reviews_map[signature_item.id] = item_reviews

    shop_gen_time = time.time() - shop_gen_start
    if not quiet and verbose:
        if CLI_ENHANCED:
            print_success(f"Generated {len(shops)} shops in {shop_gen_time:.2f}s")
        else:
            typer.echo(f"Generated {len(shops)} shops in {shop_gen_time:.2f}s")

    # 2) Jinja env
    if not quiet and verbose:
        if CLI_ENHANCED:
            print_info("Setting up template environment...")
    
    env = make_env(site_cfg["paths"]["templates_dir"])

    # 3) render home
    if not quiet and verbose:
        if CLI_ENHANCED:
            print_info("Rendering home page...")
    
    home_t = env.get_template("pages/home.html")
    # build persona hub links
    persona_links = [{"title": p.title, "tagline": p.tagline, "href": persona_hub_url(p.id)} for p in personas]
    html = home_t.render(
        site=site_cfg["site"],
        persona={"title":"Home", "tagline":"Pick a persona to explore."},
        page=_build_page_context(
            title=f"{site_cfg['site']['name']} — Home",
            h1=site_cfg["site"]["name"],
            primary_keyword="",
            city=city,
            persona=None,
            page_type="home",
        ),
        urls={"home": home_url(), "persona_hub": home_url()},
        personas=persona_links,
    )
    (out_dir / "index.html").write_text(html, encoding="utf-8")

    pages_manifest: List[Dict[str, Any]] = []
    sitemap_paths = ["/index.html"]

    # 4) per persona: keyword pages + shop detail pages
    # shops_with_details and shops_with_detail_ids already defined above
    
    # Calculate total pages to generate for progress bar
    total_pages = 0
    for persona in personas:
        primary_kw = persona.keyword_theme.get("primary", [])
        manifest = build_keyword_manifest(primary_kw, keyword_map)
        per_persona_pages = max(10, pages_target // max(len(personas), 1))
        total_pages += 1 + min(len(manifest), per_persona_pages) + len(shops_with_details)  # hub + keyword pages + shop pages
    
    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Generating pages for {len(personas)} personas...")
            print_info(f"Estimated {total_pages} pages to generate")
        else:
            typer.echo(f"Generating pages for {len(personas)} personas...")
    
    # Progress bar for page generation
    page_progress = None
    if CLI_ENHANCED and not quiet:
        page_progress = create_progress_bar(total_pages, "Generating pages")
        if page_progress:
            page_progress.__enter__()
    
    page_gen_start = time.time()
    pages_generated = 0
    
    try:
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
                page=_build_page_context(
                    title=f"{persona.title} — hub",
                    h1=persona.title,
                    primary_keyword="",
                    city=city,
                    persona=persona.model_dump(),
                    page_type="hub",
                ),
                urls={"home": home_url(), "persona_hub": persona_hub_url(persona.id)},
                pages=hub_items,
            )
            hub_path = out_dir / "personas" / persona.id / "index.html"
            hub_path.parent.mkdir(parents=True, exist_ok=True)
            hub_path.write_text(hub_html, encoding="utf-8")
            sitemap_paths.append(str(Path("/personas") / persona.id / "index.html"))
            pages_generated += 1
            if page_progress:
                page_progress.update(1)

            # keyword pages
            if not quiet and verbose:
                if CLI_ENHANCED:
                    print_info(f"  Generating {len(manifest)} keyword pages for {persona.title}...")
            
            feed_t = env.get_template("feeds/noodle_feed.html")
            for kw in manifest:
                kw_slug = slugify(kw)
                # rank shops for persona, bias by area intent if present
                # Only include shops that have detail pages generated
                area_hint = _area_from_keyword(kw, areas)
                shop_views = []
                for s in shops_with_details:  # Only use shops that will have detail pages
                    v = build_shop_view(s, persona, trait_defs, keyword=kw, use_ai=use_ai)
                    
                    # Apply keyword weaving to highlights if enabled
                    if use_keyword_weaving and seo_chips and kw and "highlights" in v:
                        try:
                            from src.seo.keyword_weaver import weave_keywords
                            from random import Random
                            rng = Random(hash(f"{s.place_id}_{kw}") % 2**32)
                            
                            # Weave keywords into highlights text
                            if isinstance(v["highlights"], str):
                                v["highlights"] = weave_keywords(
                                    description=v["highlights"],
                                    primary_keyword=kw,
                                    seo_chips=seo_chips,
                                    persona=persona.model_dump(),
                                    rng=rng,
                                )
                        except ImportError:
                            logging.warning("keyword_weaver module not available, skipping keyword weaving")
                        except Exception as e:
                            logging.warning(f"Keyword weaving failed: {e}, using original highlights")
                    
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

                page_ctx = _build_page_context(
                    title=f"{kw} — {city} ({persona.title})",
                    h1=kw,
                    primary_keyword=kw,
                    city=city,
                    persona=persona.model_dump(),
                    shops=top_shops,
                    page_type="feed",
                )
                page_ctx["tip"] = _tip_for_keyword(kw, areas)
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
                pages_generated += 1
                if page_progress:
                    page_progress.update(1)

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
                
                # Apply persona-aware language enhancement to menu items (if persona provided)
                if persona:
                    try:
                        from src.synth.descriptions import enhance_menu_item_description
                        from random import Random
                        rng = Random(hash(f"{s.place_id}_{persona.id}") % 2**32)
                        
                        # Get phrase templates if available
                        phrase_templates = None
                        try:
                            from src.config.description_loaders import load_phrase_templates
                            phrase_templates = load_phrase_templates()
                        except Exception:
                            pass
                        
                        # Enhance each menu item description with persona language
                        for item_dict in menu_items:
                            base_desc = item_dict.get("description", "")
                            if base_desc:
                                # Extract protein, noodle, broth from description or item data
                                protein = item_dict.get("protein", "pork")
                                noodle = item_dict.get("noodle", "rice_noodle")
                                broth = item_dict.get("broth", "clear_broth")
                                
                                # Enhance with persona language
                                enhanced = enhance_menu_item_description(
                                    rng=rng,
                                    base_description=base_desc,
                                    protein=protein,
                                    noodle=noodle,
                                    broth=broth,
                                    shop_traits=s.truth_traits,
                                    is_unique=(item_dict.get("name") == s.signature_dish),
                                    phrase_templates=phrase_templates,
                                    persona=persona,  # Pass persona for language preferences
                                )
                                item_dict["description"] = enhanced
                    except Exception as e:
                        logging.warning(f"Persona language enhancement failed: {e}, using original descriptions")
                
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
                
                # Apply keyword weaving if enabled (after AI enhancement if applicable)
                if use_keyword_weaving and seo_chips and shop_keyword:
                    try:
                        from src.seo.keyword_weaver import weave_keywords
                        from random import Random
                        rng = Random(hash(f"{s.place_id}_{shop_keyword}") % 2**32)
                        
                        # Weave keywords into description text components
                        if shop_descriptions and hasattr(shop_descriptions, 'front'):
                            # Convert descriptions to text and weave, then convert back
                            # For now, we'll weave into the text representation
                            # This is a simplified approach - could be enhanced to weave into individual components
                            pass  # TODO: Implement weaving into description components if needed
                    except ImportError:
                        logging.warning("keyword_weaver module not available, skipping keyword weaving")
                    except Exception as e:
                        logging.warning(f"Keyword weaving failed: {e}, using original descriptions")

                # Get reviews for this shop
                shop_reviews = shop_reviews_map.get(s.place_id, [])
                shop_reviews_data = [r.model_dump() for r in shop_reviews]
                
                # Get reviews for menu items (signature dish)
                menu_item_reviews_data = {}
                if s.signature_dish:
                    signature_item = next((item for item in s.menu if item.name == s.signature_dish), None)
                    if signature_item and signature_item.id in menu_item_reviews_map:
                        menu_item_reviews_data[signature_item.id] = [
                            r.model_dump() for r in menu_item_reviews_map[signature_item.id]
                        ]

                # Generate structured data (with fallback)
                structured_data = None
                try:
                    from src.seo.structured_data import generate_restaurant_schema
                    
                    shop_dict = {
                        "name": s.name,
                        "area": s.area,
                        "price_band": s.price_band,
                        "place_id": s.place_id,
                        "signature_dish": s.signature_dish,
                    }
                    
                    structured_data = generate_restaurant_schema(
                        shop=shop_dict,
                        city=city,
                        base_url=site_cfg["site"]["base_url"],
                        menu_items=menu_items,
                        persona_id=persona.id,
                        reviews=shop_reviews_data,
                    )
                    
                except ImportError:
                    # Fallback: structured_data module not available
                    logging.warning("structured_data module not available, skipping structured data generation")
                except Exception as e:
                    # Fallback: generation failed
                    logging.warning(f"Structured data generation failed: {e}, using fallback")

                html = detail_t.render(
                    site=site_cfg["site"],
                    persona=persona.model_dump(),
                    page=_build_page_context(
                        title=f"{s.name} — {persona.title}",
                        h1=s.name,
                        primary_keyword=shop_keyword or "",
                        city=city,
                        persona=persona.model_dump(),
                        shop={
                            "name": s.name,
                            "area": s.area,
                            "price_band": s.price_band,
                        },
                        page_type="shop",
                    ),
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
                        "structured_data": structured_data,  # Add structured data to shop context
                    },
                    menu_item_reviews=menu_item_reviews_data,
                    related_keywords=related_keywords_links,
                )
                out_path = out_dir / "personas" / persona.id / "shops" / f"{s.place_id.lower()}.html"
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(html, encoding="utf-8")
                sitemap_paths.append(str(Path("/") / str(Path("personas") / persona.id / "shops" / f"{s.place_id.lower()}.html")))
                pages_generated += 1
                if page_progress:
                    page_progress.update(1)
            pages_generated += 1
            if page_progress:
                page_progress.update(1)
    
    finally:
        if page_progress:
            try:
                page_progress.__exit__(None, None, None)
            except Exception:
                pass  # Ignore errors when closing progress bar

    # sitemap + manifest
    if not quiet:
        if CLI_ENHANCED:
            print_info("Generating sitemap and manifest...")
        else:
            typer.echo("Generating sitemap and manifest...")
    
    base_url = site_cfg["site"]["base_url"]
    sitemap_xml = build_sitemap(base_url, sitemap_paths)
    (out_dir / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")

    write_manifest(out_dir / "page_manifest.json", pages_manifest, quality=site_cfg.get("quality", {}))

    # Calculate statistics
    total_time = time.time() - start_time
    page_gen_time = time.time() - page_gen_start
    
    # Summary statistics
    stats = {
        "pages_generated": len(pages_manifest),
        "shops_generated": len(shops),
        "shops_with_details": len(shops_with_details),
        "personas": len(personas),
        "sitemap_paths": len(sitemap_paths),
        "total_time_seconds": f"{total_time:.2f}",
        "page_generation_time_seconds": f"{page_gen_time:.2f}",
        "output_directory": str(out_dir),
    }
    
    if not quiet:
        if CLI_ENHANCED:
            print_success(f"Generation complete! Built {len(pages_manifest)} pages in {total_time:.2f}s")
            if verbose:
                print_summary(stats)
        else:
            typer.echo(f"Built {len(pages_manifest)} keyword pages into {out_dir} in {total_time:.2f}s")
    
    # Print AI generation statistics if AI was enabled
    ai_config_final = site_cfg.get("ai", {})
    use_ai_final = ai_config_final.get("enabled", False) and ai_config_final.get("model")
    if use_ai_final and not quiet:
        from src.ai.generation_stats import get_stats
        stats = get_stats()
        summary = stats.get_summary()
        if summary:
            if CLI_ENHANCED:
                print_info("\nAI Generation Statistics:")
                ai_stats = {}
                for category, data in sorted(summary.items()):
                    ai_stats[f"{category.replace('_', ' ').title()}"] = (
                        f"Total: {data['total']}, "
                        f"AI: {data['ai']} ({data['ai_percent']:.1f}%), "
                        f"Fallback: {data['fallback']} ({data['fallback_percent']:.1f}%)"
                    )
                    if data['error'] > 0:
                        ai_stats[f"{category.replace('_', ' ').title()}"] += f", Errors: {data['error']}"
                print_summary(ai_stats)
            else:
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
