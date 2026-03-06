"""
Campaign generation pipeline for ad and landing page variations.
"""
from __future__ import annotations
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from random import Random
import typer

from src.config.loader import load_yaml
from src.schema.models import Persona, TraitDef, Shop
from src.schema.campaign_models import (
    CampaignConfig, CampaignVariation, CampaignManifestEntry, CampaignManifest,
    KeywordHistory, CampaignLineage
)
from src.config.campaign_loader import load_campaigns
from src.pipeline.campaign_selector import select_shops_for_campaign, select_items_for_campaign
from src.synth.generate import generate_shops
from src.render.env import make_env
from src.render.helpers import build_shop_view
from src.seo.urls import slugify

# Optional harness import (Phase 1 MVP + Phase 3)
try:
    from src.harness.types import PageSpec, WarningReport
    from src.harness.integration import wrap_text_generation_with_harness
    from src.harness.core import Harness
    HARNESS_AVAILABLE = True
except ImportError:
    HARNESS_AVAILABLE = False
    PageSpec = None
    WarningReport = None
    wrap_text_generation_with_harness = None
    Harness = None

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
    """Load trait definitions from config."""
    out = {}
    for t in cfg.get("traits", []):
        td = TraitDef(**t)
        out[td.id] = td
    return out


def _load_personas(cfg: Dict[str, Any]) -> List[Persona]:
    """Load personas from config."""
    return [Persona(**p) for p in cfg.get("personas", [])]


def _load_previous_manifest(manifest_path: Path) -> Optional[CampaignManifest]:
    """
    Load previous campaign manifest if it exists.
    
    Args:
        manifest_path: Path to campaign manifest JSON file
    
    Returns:
        CampaignManifest if file exists and is valid, None otherwise
    """
    if not manifest_path.exists():
        return None
    
    try:
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest = CampaignManifest.model_validate(manifest_data)
        return manifest
    except Exception as e:
        logging.warning(f"Could not load previous manifest from {manifest_path}: {e}")
        return None


def _get_winner_variation_id(
    campaign_id: str,
    previous_manifest: Optional[CampaignManifest]
) -> Optional[str]:
    """
    Get winner variation ID for a campaign from previous manifest.
    
    Only returns winners from active (non-archived) campaigns.
    New campaigns should not inherit winners from archived campaigns.
    
    Args:
        campaign_id: Campaign ID to look up
        previous_manifest: Previous campaign manifest (optional)
    
    Returns:
        Winner variation ID if found, None otherwise
    """
    if not previous_manifest:
        return None
    
    for entry in previous_manifest.campaigns:
        # Only get winners from active (non-archived) campaigns
        # New campaigns should start fresh without winners
        if (entry.campaign_id == campaign_id 
            and not entry.is_archived 
            and entry.winner_variation_id):
            return entry.winner_variation_id
    
    return None


def _load_winning_keywords(
    previous_manifest: Optional[CampaignManifest],
    campaigns_config_path: str = "configs/campaigns.yaml"
) -> Dict[str, List[str]]:
    """
    Load winning keywords from previous manifest.
    
    Args:
        previous_manifest: Previous campaign manifest (optional)
        campaigns_config_path: Path to campaigns config
    
    Returns:
        Dict mapping persona_id -> list of winning keywords
    """
    if not previous_manifest:
        return {}
    
    from src.config.campaign_loader import load_campaigns
    campaigns = load_campaigns(campaigns_config_path)
    campaign_dict = {c.id: c for c in campaigns}
    
    winning_keywords: Dict[str, List[str]] = {}
    
    for entry in previous_manifest.campaigns:
        if not entry.winner_variation_id:
            continue
        
        campaign = campaign_dict.get(entry.campaign_id)
        if not campaign:
            continue
        
        persona_id = entry.persona_id
        target_keyword = campaign.target_keyword
        
        if persona_id not in winning_keywords:
            winning_keywords[persona_id] = []
        
        if target_keyword not in winning_keywords[persona_id]:
            winning_keywords[persona_id].append(target_keyword)
    
    return winning_keywords


def _apply_winner_to_variations(
    variations: List[CampaignVariation],
    winner_variation_id: Optional[str]
) -> List[CampaignVariation]:
    """
    Apply winner status to variations based on previous winner.
    
    IMPORTANT: First clears all winner flags to prevent multiple winners,
    then marks only the matching variation as winner.
    
    Args:
        variations: List of campaign variations
        winner_variation_id: Winner variation ID from previous run (optional)
    
    Returns:
        Updated list of variations with is_winner flags set
    """
    # First, clear ALL winner flags to prevent multiple winners
    for variation in variations:
        variation.is_winner = False
    
    # Then mark only the FIRST matching variation as winner (if provided)
    # This prevents duplicate variations with the same ID from all being marked
    if winner_variation_id:
        for variation in variations:
            if variation.variation_id == winner_variation_id:
                variation.is_winner = True
                break  # Only mark the first occurrence
    
    return variations


def _create_page_spec(
    campaign: CampaignConfig,
    persona: Persona,
    channel: str
) -> Optional[PageSpec]:
    """
    Create PageSpec from campaign and persona (for harness).
    
    Args:
        campaign: Campaign configuration
        persona: Persona object
        channel: Channel type ("ad" or "landing")
    
    Returns:
        PageSpec if harness available, None otherwise
    """
    if not HARNESS_AVAILABLE or PageSpec is None:
        return None
    
    try:
        return PageSpec(
            vertical="noodles",
            service=campaign.campaign_type,
            offer=campaign.target_keyword,
            persona_id=campaign.persona_id,
            intent=campaign.target_keyword.replace(" ", "_").lower(),
            channel=channel,
            locale="en",
            constraints={
                "claims_allowed": [],
                "claims_banned": []
            }
        )
    except Exception as e:
        logging.warning(f"Could not create PageSpec for harness: {e}")
        return None


def _generate_headline(
    campaign: CampaignConfig,
    persona: Persona,
    variation_type: str,
    shop: Optional[Shop] = None,
    item: Optional[Any] = None,
    phrase_templates: Optional[Dict[str, Any]] = None,
    seo_chips: Optional[Dict[str, Any]] = None,
    winning_keywords: Optional[Dict[str, List[str]]] = None,
    keyword_promotion_config: Optional[Dict[str, Any]] = None,
    rng: Optional[Random] = None
) -> str:
    """
    Generate headline for ad or landing page variation using phrase_templates, 
    sentence_patterns, and seo_chips for persona-aligned content.
    Supports keyword promotion from winning variations.
    
    Args:
        campaign: Campaign configuration
        persona: Persona object
        variation_type: Variation type (headline_focus, cta_style, etc.)
        shop: Shop object (optional)
        item: Menu item object (optional)
        phrase_templates: Phrase templates config
        seo_chips: SEO chips config
        winning_keywords: Dict of persona_id -> [winning keywords] (optional)
        keyword_promotion_config: Keyword promotion config (optional)
        rng: Random number generator
    
    Returns:
        Generated headline string
    """
    if rng is None:
        rng = Random()
    
    target_keyword = campaign.target_keyword
    persona_dict = persona.model_dump()
    
    # Apply keyword promotion: use winning keywords with fuzzy variation
    if winning_keywords and keyword_promotion_config and keyword_promotion_config.get("enabled", False):
        persona_winning_keywords = winning_keywords.get(persona.id, [])
        fuzzy_ratio = keyword_promotion_config.get("fuzzy_variation", 0.3)
        
        if persona_winning_keywords and rng.random() > fuzzy_ratio:
            # 70% chance: use winning keyword
            target_keyword = rng.choice(persona_winning_keywords)
    
    # Try to use SEO chips for keyword variants
    keyword_variant = target_keyword
    if seo_chips:
        try:
            from src.seo.chip_selector import select_seo_chips
            
            # Apply boost to winning keywords if promotion enabled
            boost_multiplier = 1.0
            if winning_keywords and keyword_promotion_config and keyword_promotion_config.get("enabled", False):
                persona_winning_keywords = winning_keywords.get(persona.id, [])
                if target_keyword in persona_winning_keywords:
                    boost_multiplier = keyword_promotion_config.get("boost_multiplier", 2.0)
            
            chips = select_seo_chips(
                primary_keyword=target_keyword,
                seo_chips=seo_chips,
                persona=persona_dict,
                rng=rng,
                max_chips=1
            )
            if chips:
                # Use synonym or semantic term as variant
                keyword_variant = chips[0]
        except Exception:
            pass  # Fallback to original keyword
    
    # Get persona-specific language if available
    persona_phrases = []
    persona_adjectives = []
    if phrase_templates and "persona_tones" in phrase_templates:
        persona_tone = phrase_templates["persona_tones"].get(persona.id, {})
        persona_phrases = persona_tone.get("phrases", [])
        persona_adjectives = persona_tone.get("adjectives", [])
    
    # Build headline patterns based on variation type
    headlines = []
    
    if variation_type == "headline_focus":
        # Headline-focused variation - emphasize the keyword and persona benefits
        if shop:
            if persona_phrases:
                phrase = persona_phrases[hash(f"{campaign.id}_{shop.place_id}") % len(persona_phrases)]
                headlines.append(f"{shop.name}: {keyword_variant.title()} - {phrase}")
            headlines.append(f"{shop.name}: {keyword_variant.title()} in {shop.area}")
            headlines.append(f"Discover {keyword_variant.title()} at {shop.name}")
            if persona_adjectives:
                adj = persona_adjectives[hash(f"{campaign.id}_{variation_type}") % len(persona_adjectives)]
                headlines.append(f"{adj.title()} {keyword_variant.title()} at {shop.name}")
        elif item:
            item_name = item.name if hasattr(item, 'name') else str(item)
            headlines.append(f"{item_name}: {keyword_variant.title()}")
            headlines.append(f"Try {item_name} - {keyword_variant.title()}")
            if persona_phrases:
                phrase = persona_phrases[hash(f"{campaign.id}_{item_name}") % len(persona_phrases)]
                headlines.append(f"{item_name} - {phrase}")
        else:
            # Landing page headline
            if persona_phrases:
                phrase = persona_phrases[hash(campaign.id) % len(persona_phrases)]
                headlines.append(f"Best {keyword_variant.title()} - {phrase}")
            headlines.append(f"Top {keyword_variant.title()} for {persona.title}")
            headlines.append(f"Best {keyword_variant.title()} for {persona.title}")
    else:
        # Default headline
        if shop:
            headlines.append(f"{shop.name} - {keyword_variant.title()}")
            if persona_adjectives:
                adj = persona_adjectives[hash(f"{campaign.id}_default") % len(persona_adjectives)]
                headlines.append(f"{adj.title()} {keyword_variant.title()} at {shop.name}")
        elif item:
            item_name = item.name if hasattr(item, 'name') else str(item)
            headlines.append(f"{item_name} - {keyword_variant.title()}")
        else:
            headlines.append(f"{keyword_variant.title()} for {persona.title}")
    
    # Fallback if no headlines generated
    if not headlines:
        if shop:
            headlines = [f"{shop.name} - {target_keyword.title()}"]
        elif item:
            item_name = item.name if hasattr(item, 'name') else str(item)
            headlines = [f"{item_name} - {target_keyword.title()}"]
        else:
            headlines = [f"{target_keyword.title()} for {persona.title}"]
    
    # Select deterministically based on campaign ID, variation type, and entity
    entity_id = shop.place_id if shop else (item.id if hasattr(item, 'id') else str(item) if item else "")
    seed = hash(f"{campaign.id}_{variation_type}_{entity_id}")
    idx = seed % len(headlines)
    return headlines[idx]


def _generate_cta(
    campaign: CampaignConfig,
    persona: Persona,
    variation_type: str,
    shop: Optional[Shop] = None,
    item: Optional[Any] = None,
    phrase_templates: Optional[Dict[str, Any]] = None,
    seo_chips: Optional[Dict[str, Any]] = None,
    winning_keywords: Optional[Dict[str, List[str]]] = None,
    keyword_promotion_config: Optional[Dict[str, Any]] = None,
    rng: Optional[Random] = None
) -> str:
    """
    Generate CTA text for ad or landing page variation using persona-aligned language.
    Supports keyword promotion from winning variations.
    
    Args:
        campaign: Campaign configuration
        persona: Persona object
        variation_type: Variation type (cta_style, etc.)
        shop: Shop object (optional)
        item: Menu item object (optional)
        phrase_templates: Phrase templates config (optional)
        seo_chips: SEO chips config (optional)
        winning_keywords: Dict of persona_id -> [winning keywords] (optional)
        keyword_promotion_config: Keyword promotion config (optional)
        rng: Random number generator
    
    Returns:
        Generated CTA text string
    """
    if rng is None:
        rng = Random()
    
    # Get persona-specific language if available
    persona_phrases = []
    if phrase_templates and "persona_tones" in phrase_templates:
        persona_tone = phrase_templates["persona_tones"].get(persona.id, {})
        persona_phrases = persona_tone.get("phrases", [])
    
    # CTA templates based on variation type
    ctas = []
    
    if variation_type == "cta_style":
        # Multiple CTA style variations
        if shop:
            ctas = [
                f"Explore {shop.name}",
                f"Visit {shop.name}",
                f"Discover {shop.name}",
                f"Check Out {shop.name}",
            ]
            if persona_phrases:
                # Add persona-specific CTAs
                for phrase in persona_phrases[:2]:
                    if "work" in phrase.lower() or "quiet" in phrase.lower():
                        ctas.append(f"Find Your {phrase.title()} Spot")
        elif item:
            item_name = item.name if hasattr(item, 'name') else str(item)
            ctas = [
                f"Order {item_name}",
                f"Try {item_name}",
                f"Get {item_name}",
                f"Taste {item_name}",
            ]
        else:
            ctas = [
                "Browse All Options",
                "See All Recommendations",
                "Explore Recommendations",
                "View All Options",
            ]
            if persona_phrases:
                ctas.append("Find Your Perfect Match")
    else:
        # Default CTA
        if shop:
            ctas = [f"Explore {shop.name}"]
        elif item:
            item_name = item.name if hasattr(item, 'name') else str(item)
            ctas = [f"Order {item_name}"]
        else:
            ctas = ["Browse All Options"]
    
    # Fallback if no CTAs generated
    if not ctas:
        if shop:
            ctas = [f"Explore {shop.name}"]
        elif item:
            item_name = item.name if hasattr(item, 'name') else str(item)
            ctas = [f"Order {item_name}"]
        else:
            ctas = ["Browse All Options"]
    
    # Select deterministically based on campaign ID, variation type, and entity
    entity_id = shop.place_id if shop else (item.id if hasattr(item, 'id') else str(item) if item else "")
    seed = hash(f"{campaign.id}_{variation_type}_cta_{entity_id}")
    idx = seed % len(ctas)
    return ctas[idx]


def _select_template(
    campaign: CampaignConfig,
    variation_type: str,
    campaign_type: str,
    template_list: List[str],
    variation_idx: int,
    is_landing_page: bool = False
) -> str:
    """
    Select template based on variation type and index.
    
    Args:
        campaign: Campaign configuration
        variation_type: Variation type
        campaign_type: Campaign type (shop_promotion, item_promotion, mixed)
        template_list: List of available templates
        variation_idx: Index of variation (0-based)
        is_landing_page: Whether we're selecting a landing page template (vs ad template)
    
    Returns:
        Template path string
    """
    if not template_list:
        # Fallback to default templates
        if is_landing_page:
            return "pages/campaign_landing_a.html"
        else:
            # For ad templates, use campaign type to determine default
            if campaign_type == "shop_promotion":
                return "ads/shop_promotion_a.html"
            elif campaign_type == "item_promotion":
                return "ads/item_promotion_a.html"
            else:
                return "pages/campaign_landing_a.html"
    
    # Filter templates by type for ad templates (not landing pages)
    # Landing pages should use all templates in the list
    filtered_templates = template_list
    if not is_landing_page:
        # For ad templates, filter by type for mixed campaigns
        if campaign_type == "shop_promotion":
            filtered_templates = [t for t in template_list if "shop_promotion" in t]
            if not filtered_templates:
                # Fallback if no shop promotion templates found
                filtered_templates = ["ads/shop_promotion_a.html"]
        elif campaign_type == "item_promotion":
            filtered_templates = [t for t in template_list if "item_promotion" in t]
            if not filtered_templates:
                # Fallback if no item promotion templates found
                filtered_templates = ["ads/item_promotion_a.html"]
        # For mixed campaigns, don't filter - use all templates (caller should handle filtering)
    
    # Select template deterministically based on variation index
    template_idx = variation_idx % len(filtered_templates)
    return filtered_templates[template_idx]


def _generate_ad_variations(
    campaign: CampaignConfig,
    persona: Persona,
    selected_shops: List[Tuple[Shop, float]],
    selected_items: List[Tuple[Any, Shop, float]],
    env: Any,
    campaigns_dir: Path,
    city: str,
    phrase_templates: Optional[Dict[str, Any]],
    sentence_patterns: Optional[Dict[str, Any]],
    seo_chips: Optional[Dict[str, Any]],
    trait_defs: Dict[str, TraitDef],
    rng: Random,
    winning_keywords: Optional[Dict[str, List[str]]] = None,
    keyword_promotion_config: Optional[Dict[str, Any]] = None,
    quiet: bool = False,
    use_harness: bool = False
) -> List[CampaignVariation]:
    """
    Generate ad variations for a campaign.
    
    Args:
        campaign: Campaign configuration
        persona: Persona object
        selected_shops: Selected shops with scores
        selected_items: Selected items with scores
        env: Jinja template environment
        campaigns_dir: Campaigns output directory
        city: City name
        phrase_templates: Phrase templates config
        sentence_patterns: Sentence patterns config
        seo_chips: SEO chips config
        trait_defs: Trait definitions
        rng: Random number generator
        quiet: Quiet mode flag
    
    Returns:
        List of CampaignVariation objects
    """
    variations = []
    num_variations = campaign.ab_test.variations_per_campaign if campaign.ab_test.enabled else 1
    variation_types = campaign.ab_test.variation_types if campaign.ab_test.variation_types else ["default"]
    
    # Determine what to promote (shops or items)
    promote_shops = campaign.campaign_type in ("shop_promotion", "mixed") and selected_shops
    promote_items = campaign.campaign_type in ("item_promotion", "mixed") and selected_items
    
    for var_idx in range(num_variations):
        variation_type = variation_types[var_idx % len(variation_types)]
        variation_id = f"ad_{var_idx:03d}_{variation_type}"
        
        # Generate ads for each selected shop/item
        if promote_shops:
            # Select shop promotion template for shop ads
            shop_template_path = _select_template(
                campaign, variation_type, "shop_promotion", campaign.ad_templates, var_idx, is_landing_page=False
            )
            try:
                shop_template = env.get_template(shop_template_path)
            except Exception as e:
                if quiet:
                    print_error(f"Template {shop_template_path} not found: {e}, skipping shop ads")
                else:
                    print_warning(f"Template {shop_template_path} not found: {e}, skipping shop ads")
                shop_template = None
            
            if shop_template:
                for shop, score in selected_shops:
                    # #region agent log
                    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                        import json
                        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:514", "message": "Processing shop for shop promotion ad", "data": {"campaign_id": campaign.id, "variation_id": variation_id, "shop_name": shop.name, "shop_has_menu": hasattr(shop, "menu") and shop.menu is not None}, "timestamp": int(time.time() * 1000)}) + "\n")
                    # #endregion
                    
                    # Build shop view
                    shop_view = build_shop_view(shop, persona, trait_defs)
                    shop_view["persona_score"] = score
                    
                    # #region agent log
                    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                        import json
                        shop_menu_items = shop_view.get("menu", []) if isinstance(shop_view, dict) else []
                        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:520", "message": "Shop view built", "data": {"campaign_id": campaign.id, "shop_view_keys": list(shop_view.keys()) if isinstance(shop_view, dict) else [], "menu_items_count": len(shop_menu_items) if shop_menu_items else 0}, "timestamp": int(time.time() * 1000)}) + "\n")
                    # #endregion
                    
                    # Generate headline and CTA
                    headline = _generate_headline(
                        campaign, persona, variation_type, shop=shop,
                        phrase_templates=phrase_templates, seo_chips=seo_chips,
                        winning_keywords=winning_keywords, keyword_promotion_config=keyword_promotion_config,
                        rng=rng
                    )
                    cta_text = _generate_cta(
                        campaign, persona, variation_type, shop=shop,
                        phrase_templates=phrase_templates, seo_chips=seo_chips,
                        winning_keywords=winning_keywords, keyword_promotion_config=keyword_promotion_config,
                        rng=rng
                    )
                    
                    # Apply harness validation if enabled (Phase 1 MVP)
                    if use_harness and HARNESS_AVAILABLE and wrap_text_generation_with_harness:
                        try:
                            page_spec = _create_page_spec(campaign, persona, "ad")
                            if page_spec:
                                # Validate and score headline
                                headline, headline_warnings, headline_score = wrap_text_generation_with_harness(
                                    text=headline,
                                    block_type="headline",
                                    block_id=f"{variation_id}_headline",
                                    page_spec=page_spec,
                                    keywords=[campaign.target_keyword]
                                )
                                
                                # Validate and score CTA
                                cta_text, cta_warnings, cta_score = wrap_text_generation_with_harness(
                                    text=cta_text,
                                    block_type="cta",
                                    block_id=f"{variation_id}_cta",
                                    page_spec=page_spec,
                                    keywords=[campaign.target_keyword]
                                )
                                
                                # Log warnings if any
                                if headline_warnings or cta_warnings:
                                    total_warnings = len(headline_warnings) + len(cta_warnings)
                                    if not quiet:
                                        print_warning(f"Harness warnings for {variation_id}: "
                                                    f"{total_warnings} warnings "
                                                    f"(headline: {headline_score:.2f}, cta: {cta_score:.2f})")
                        except Exception as e:
                            # Fallback to original text if harness fails
                            logging.warning(f"Harness validation failed for {variation_id}: {e}, using original text")
                            if not quiet:
                                print_warning(f"Harness validation failed, using original text: {e}")
                    
                    # Build landing URL using URL function
                    from src.seo.urls import campaign_landing_url
                    landing_url = campaign_landing_url(campaign.id, f"landing_000_{variation_type}")
                    # Remove leading slash for relative path in templates
                    if landing_url.startswith("/"):
                        landing_url = landing_url[1:]
                    
                    # Build page context
                    page_context = {
                        "title": headline,
                        "h1": headline,
                        "generated_at": datetime.now().strftime("%Y-%m-%d"),
                    }
                    
                    # #region agent log
                    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                        import json
                        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:548", "message": "Rendering shop promotion template", "data": {"campaign_id": campaign.id, "variation_id": variation_id, "template_vars": ["campaign", "shop", "persona", "landing_url", "page", "urls", "site"]}, "timestamp": int(time.time() * 1000)}) + "\n")
                    # #endregion
                    
                    # Render template
                    try:
                        ad_html = shop_template.render(
                            campaign={
                                "headline": headline,
                                "cta_text": cta_text,
                                "target_keyword": campaign.target_keyword,
                                "show_subheadline": variation_type == "headline_focus",
                                "show_reviews": variation_type == "social_proof",
                            },
                            shop=shop_view,
                            persona=persona.model_dump(),
                            landing_url=landing_url,
                            page=page_context,
                            urls={"home": "/", "persona_hub": f"/personas/{persona.id}"},
                            site={"demo_mode": True}
                        )
                        # #region agent log
                        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                            import json
                            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:575", "message": "Shop promotion template rendered successfully", "data": {"campaign_id": campaign.id, "variation_id": variation_id}, "timestamp": int(time.time() * 1000)}) + "\n")
                        # #endregion
                    except Exception as e:
                        # #region agent log
                        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                            import json
                            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:580", "message": "Shop promotion template render failed", "data": {"campaign_id": campaign.id, "variation_id": variation_id, "error": str(e), "error_type": type(e).__name__}, "timestamp": int(time.time() * 1000)}) + "\n")
                        # #endregion
                        raise
                    
                    # Write ad file
                    ad_dir = campaigns_dir / campaign.id / "ads"
                    ad_dir.mkdir(parents=True, exist_ok=True)
                    ad_file = ad_dir / f"{variation_id}_shop_{shop.place_id}.html"
                    ad_file.write_text(ad_html, encoding="utf-8")
                    
                    # Create variation record
                    variation = CampaignVariation(
                        campaign_id=campaign.id,
                        variation_id=f"{variation_id}_shop_{shop.place_id}",
                        variation_type=variation_type,
                        template=shop_template_path,
                        output_path=str(ad_file.relative_to(campaigns_dir.parent)),
                        shops=[{"place_id": shop.place_id, "name": shop.name, "score": score}],
                        items=None,
                        is_winner=False,
                        headline=headline,
                        cta_text=cta_text
                    )
                    variations.append(variation)
        
        if promote_items:
            # Select item promotion template for item ads
            item_template_path = _select_template(
                campaign, variation_type, "item_promotion", campaign.ad_templates, var_idx, is_landing_page=False
            )
            try:
                item_template = env.get_template(item_template_path)
            except Exception as e:
                if quiet:
                    print_error(f"Template {item_template_path} not found: {e}, skipping item ads")
                else:
                    print_warning(f"Template {item_template_path} not found: {e}, skipping item ads")
                item_template = None
            
            if item_template:
                for item, shop, score in selected_items:
                    # Generate headline and CTA
                    headline = _generate_headline(
                        campaign, persona, variation_type, shop=shop, item=item,
                        phrase_templates=phrase_templates, seo_chips=seo_chips,
                        winning_keywords=winning_keywords, keyword_promotion_config=keyword_promotion_config,
                        rng=rng
                    )
                    cta_text = _generate_cta(
                        campaign, persona, variation_type, item=item,
                        phrase_templates=phrase_templates, seo_chips=seo_chips,
                        winning_keywords=winning_keywords, keyword_promotion_config=keyword_promotion_config,
                        rng=rng
                    )
                    
                    # Build landing URL using URL function
                    from src.seo.urls import campaign_landing_url
                    landing_url = campaign_landing_url(campaign.id, f"landing_000_{variation_type}")
                    # Remove leading slash for relative path in templates
                    if landing_url.startswith("/"):
                        landing_url = landing_url[1:]
                    
                    # Render template - convert Pydantic models to dict
                    from src.schema.models import MenuItem
                    
                    # #region agent log
                    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                        import json
                        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:624", "message": "Processing item for ad template", "data": {"item_type": type(item).__name__, "item_is_none": item is None, "campaign_id": campaign.id, "variation_id": variation_id}, "timestamp": int(time.time() * 1000)}) + "\n")
                    # #endregion
                    
                    if item is None:
                        # Safety check: skip if item is None
                        # #region agent log
                        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                            import json
                            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:630", "message": "Item is None - skipping ad generation", "data": {"campaign_id": campaign.id}, "timestamp": int(time.time() * 1000)}) + "\n")
                        # #endregion
                        continue
                    elif isinstance(item, MenuItem):
                        item_dict = item.model_dump()
                        # Ensure is_unique exists (should be in model, but be safe)
                        if "is_unique" not in item_dict:
                            item_dict["is_unique"] = getattr(item, "is_unique", False)
                    elif isinstance(item, dict):
                        item_dict = item
                        # Ensure is_unique exists in dict
                        if "is_unique" not in item_dict:
                            item_dict["is_unique"] = False
                    else:
                        # Fallback: create minimal dict with required fields
                        item_dict = {"name": str(item), "is_unique": False}
                    
                    # #region agent log
                    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                        import json
                        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:648", "message": "Item dict created for ad template", "data": {"item_dict_keys": list(item_dict.keys()), "has_is_unique": "is_unique" in item_dict, "campaign_id": campaign.id}, "timestamp": int(time.time() * 1000)}) + "\n")
                    # #endregion
                    
                    # Build page context
                    page_context = {
                        "title": headline,
                        "h1": headline,
                        "generated_at": datetime.now().strftime("%Y-%m-%d"),
                    }
                    
                    # #region agent log
                    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                        import json
                        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:669", "message": "Rendering item ad template", "data": {"campaign_id": campaign.id, "variation_id": variation_id, "item_dict_present": item_dict is not None, "item_dict_keys": list(item_dict.keys()) if item_dict else []}, "timestamp": int(time.time() * 1000)}) + "\n")
                    # #endregion
                    
                    # Render template
                    try:
                        ad_html = item_template.render(
                            campaign={
                                "headline": headline,
                                "cta_text": cta_text,
                                "target_keyword": campaign.target_keyword,
                            },
                            item=item_dict,
                            shop={"name": shop.name, "area": shop.area, "place_id": shop.place_id},
                            persona=persona.model_dump(),
                            landing_url=landing_url,
                            page=page_context,
                            urls={"home": "/", "persona_hub": f"/personas/{persona.id}"},
                            site={"demo_mode": True}
                        )
                        # #region agent log
                        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                            import json
                            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:690", "message": "Item ad template rendered successfully", "data": {"campaign_id": campaign.id, "variation_id": variation_id}, "timestamp": int(time.time() * 1000)}) + "\n")
                        # #endregion
                    except Exception as e:
                        # #region agent log
                        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                            import json
                            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:695", "message": "Item ad template render failed", "data": {"campaign_id": campaign.id, "variation_id": variation_id, "error": str(e), "error_type": type(e).__name__}, "timestamp": int(time.time() * 1000)}) + "\n")
                        # #endregion
                        raise
                    
                    # Write ad file
                    ad_dir = campaigns_dir / campaign.id / "ads"
                    ad_dir.mkdir(parents=True, exist_ok=True)
                    # Get item ID safely
                    item_id = item_dict.get("id") if isinstance(item_dict, dict) else (getattr(item, "id", None) if item else None)
                    if not item_id:
                        item_id = item_dict.get("name", "unknown")
                    ad_file = ad_dir / f"{variation_id}_item_{item_id}.html"
                    ad_file.write_text(ad_html, encoding="utf-8")
                    
                    # Create variation record
                    variation = CampaignVariation(
                        campaign_id=campaign.id,
                        variation_id=f"{variation_id}_item_{item_id}",
                        variation_type=variation_type,
                        template=item_template_path,
                        output_path=str(ad_file.relative_to(campaigns_dir.parent)),
                        shops=[{"place_id": shop.place_id, "name": shop.name}],
                        items=[{"id": item_dict.get("id", item_id), "name": item_dict.get("name", "Unknown"), "score": score}],
                        is_winner=False,
                        headline=headline,
                        cta_text=cta_text
                    )
                    variations.append(variation)
    
    return variations


def _generate_landing_page_variations(
    campaign: CampaignConfig,
    persona: Persona,
    selected_shops: List[Tuple[Shop, float]],
    selected_items: List[Tuple[Any, Shop, float]],
    env: Any,
    campaigns_dir: Path,
    city: str,
    phrase_templates: Optional[Dict[str, Any]],
    sentence_patterns: Optional[Dict[str, Any]],
    seo_chips: Optional[Dict[str, Any]],
    trait_defs: Dict[str, TraitDef],
    rng: Random,
    winning_keywords: Optional[Dict[str, List[str]]] = None,
    keyword_promotion_config: Optional[Dict[str, Any]] = None,
    quiet: bool = False,
    use_harness: bool = False
) -> List[CampaignVariation]:
    """
    Generate landing page variations for a campaign.
    
    Args:
        campaign: Campaign configuration
        persona: Persona object
        selected_shops: Selected shops with scores
        selected_items: Selected items with scores
        env: Jinja template environment
        campaigns_dir: Campaigns output directory
        city: City name
        phrase_templates: Phrase templates config
        sentence_patterns: Sentence patterns config
        seo_chips: SEO chips config
        trait_defs: Trait definitions
        rng: Random number generator
        quiet: Quiet mode flag
    
    Returns:
        List of CampaignVariation objects
    """
    variations = []
    num_variations = campaign.ab_test.variations_per_campaign if campaign.ab_test.enabled else 1
    variation_types = campaign.ab_test.variation_types if campaign.ab_test.variation_types else ["default"]
    
    for var_idx in range(num_variations):
        variation_type = variation_types[var_idx % len(variation_types)]
        variation_id = f"landing_{var_idx:03d}_{variation_type}"
        
        # Select template
        template_path = _select_template(
            campaign, variation_type, campaign.campaign_type, campaign.landing_templates, var_idx, is_landing_page=True
        )
        
        # #region agent log
        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
            import json
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:824", "message": "Selecting landing page template", "data": {"campaign_id": campaign.id, "campaign_type": campaign.campaign_type, "landing_templates": campaign.landing_templates, "selected_template": template_path, "variation_idx": var_idx}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        
        try:
            template = env.get_template(template_path)
        except Exception as e:
            # Always show errors, but warnings only if not quiet
            if quiet:
                print_error(f"Template {template_path} not found: {e}, skipping")
            else:
                print_warning(f"Template {template_path} not found: {e}, skipping")
            continue
        
        # Build shop views
        shop_views = []
        for shop, score in selected_shops:
            shop_view = build_shop_view(shop, persona, trait_defs)
            shop_view["persona_score"] = score
            shop_views.append(shop_view)
        
        # Build item views (items are tuples of (item, shop) for template compatibility)
        from src.schema.models import MenuItem
        item_views = []
        for item, shop, score in selected_items:
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H1", "location": f"{__file__}:763", "message": "Processing item for landing page", "data": {"item_type": type(item).__name__, "item_is_none": item is None, "item_has_id": hasattr(item, "id") if item else False, "shop_name": shop.name if shop else None}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            
            if item is None:
                # #region agent log
                with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                    import json
                    f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H1", "location": f"{__file__}:770", "message": "Item is None - skipping", "data": {"shop_name": shop.name if shop else None}, "timestamp": int(time.time() * 1000)}) + "\n")
                # #endregion
                continue
                
            if isinstance(item, MenuItem):
                item_dict = item.model_dump()
            elif isinstance(item, dict):
                item_dict = item
                # Ensure is_unique exists in dict
                if "is_unique" not in item_dict:
                    item_dict["is_unique"] = False
            else:
                # Fallback: create minimal dict with required fields
                item_dict = {"name": str(item), "is_unique": False}
            
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H1", "location": f"{__file__}:785", "message": "Item dict created for landing page", "data": {"item_dict_keys": list(item_dict.keys()), "has_is_unique": "is_unique" in item_dict, "item_name": item_dict.get("name", "N/A")}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            
            shop_dict = {"name": shop.name, "area": shop.area, "place_id": shop.place_id}
            # Template expects (item, shop) tuple, not (item, shop, score)
            item_views.append((item_dict, shop_dict))
        
        # Generate campaign description
        campaign_desc = campaign.description or f"Discover the best {campaign.target_keyword} for {persona.title} in {city}."
        
        # Generate headline and CTA
        headline = _generate_headline(
            campaign, persona, variation_type,
            phrase_templates=phrase_templates, seo_chips=seo_chips,
            winning_keywords=winning_keywords, keyword_promotion_config=keyword_promotion_config,
            rng=rng
        )
        cta_text = _generate_cta(
            campaign, persona, variation_type,
            phrase_templates=phrase_templates, seo_chips=seo_chips,
            winning_keywords=winning_keywords, keyword_promotion_config=keyword_promotion_config,
            rng=rng
        )
        
        # Apply harness validation if enabled (Phase 1 MVP)
        if use_harness and HARNESS_AVAILABLE and wrap_text_generation_with_harness:
            try:
                page_spec = _create_page_spec(campaign, persona, "landing")
                if page_spec:
                    # Validate and score headline
                    headline, headline_warnings, headline_score = wrap_text_generation_with_harness(
                        text=headline,
                        block_type="headline",
                        block_id=f"{variation_id}_headline",
                        page_spec=page_spec,
                        keywords=[campaign.target_keyword]
                    )
                    
                    # Validate and score CTA
                    cta_text, cta_warnings, cta_score = wrap_text_generation_with_harness(
                        text=cta_text,
                        block_type="cta",
                        block_id=f"{variation_id}_cta",
                        page_spec=page_spec,
                        keywords=[campaign.target_keyword]
                    )
                    
                    # Log warnings if any
                    if headline_warnings or cta_warnings:
                        total_warnings = len(headline_warnings) + len(cta_warnings)
                        if not quiet:
                            print_warning(f"Harness warnings for {variation_id}: "
                                        f"{total_warnings} warnings "
                                        f"(headline: {headline_score:.2f}, cta: {cta_score:.2f})")
            except Exception as e:
                # Fallback to original text if harness fails
                logging.warning(f"Harness validation failed for {variation_id}: {e}, using original text")
                if not quiet:
                    print_warning(f"Harness validation failed, using original text: {e}")
        
        # Build URLs
        from src.seo.urls import persona_hub_url
        urls = {
            "home": "/",
            "persona_hub": persona_hub_url(persona.id)
        }
        
        # Build page context with SEO metadata (C8.3)
        page_context = {
            "title": campaign.name,
            "h1": headline,
            "generated_at": datetime.now().strftime("%Y-%m-%d"),
            "primary_keyword": campaign.target_keyword,
        }
        
        # Optimize title (with fallback)
        try:
            from src.seo.title_optimizer import optimize_title
            page_context["title"] = optimize_title(
                base_title=campaign.name,
                primary_keyword=campaign.target_keyword,
                city=city,
                persona=persona.model_dump(),
                page_type="campaign_landing",
            )
        except Exception as e:
            logging.debug(f"Title optimization failed: {e}, using base title")
        
        # Generate meta description (with fallback)
        try:
            from src.seo.meta_generator import generate_meta_description, generate_unique_meta_description
            
            meta_desc = generate_meta_description(
                page=page_context,
                keyword=campaign.target_keyword,
                persona=persona.model_dump(),
                city=city,
                shops=shop_views if shop_views else None,
            )
            
            # Make it unique using campaign ID
            unique_id = f"{campaign.id}_{variation_id}"
            page_context["meta_description"] = generate_unique_meta_description(meta_desc, unique_id)
        except Exception as e:
            logging.debug(f"Meta description generation failed: {e}")
            # Fallback: use campaign description
            page_context["meta_description"] = campaign_desc[:155] if campaign_desc else None
        
        # #region agent log
        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
            import json
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H1", "location": f"{__file__}:844", "message": "Rendering landing page template", "data": {"campaign_id": campaign.id, "variation_id": variation_id, "template_path": template_path, "item_views_count": len(item_views), "shop_views_count": len(shop_views), "items_is_none": item_views is None, "has_items": item_views is not None and len(item_views) > 0, "has_shops": shop_views is not None and len(shop_views) > 0}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        
        # Render template
        try:
            landing_html = template.render(
                campaign={
                    "name": campaign.name,
                    "description": campaign_desc,
                    "target_keyword": campaign.target_keyword,
                    "show_social_proof": variation_type == "social_proof",
                    "cta_text": cta_text,
                    "selection": {
                        "min_score": campaign.selection.min_score,
                        "top_n": campaign.selection.top_n,
                    },
                },
                persona=persona.model_dump(),
                shops=shop_views if shop_views else None,
                items=item_views if item_views else None,
                city=city,
                urls=urls,
                page=page_context,
                site={"demo_mode": True}
            )
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H1", "location": f"{__file__}:865", "message": "Landing page template rendered successfully", "data": {"campaign_id": campaign.id, "variation_id": variation_id}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
        except Exception as e:
            # #region agent log
            import traceback
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                tb_str = traceback.format_exc()
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H1", "location": f"{__file__}:870", "message": "Landing page template render failed", "data": {"campaign_id": campaign.id, "variation_id": variation_id, "template_path": template_path, "error": str(e), "error_type": type(e).__name__, "traceback": tb_str}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            raise
        
        # Write landing page file
        landing_dir = campaigns_dir / campaign.id / "landing"
        landing_dir.mkdir(parents=True, exist_ok=True)
        landing_file = landing_dir / f"{variation_id}.html"
        landing_file.write_text(landing_html, encoding="utf-8")
        
        # Create variation record
        variation = CampaignVariation(
            campaign_id=campaign.id,
            variation_id=variation_id,
            variation_type=variation_type,
            template=template_path,
            output_path=str(landing_file.relative_to(campaigns_dir.parent)),
            shops=[{"place_id": s.place_id, "name": s.name, "score": score} for s, score in selected_shops],
            items=[{"id": item.id if hasattr(item, 'id') else str(item), "name": item.name if hasattr(item, 'name') else str(item), "shop": shop.name, "score": score} for item, shop, score in selected_items],
            is_winner=False,
            headline=headline,
            cta_text=cta_text
        )
        variations.append(variation)
    
    return variations


@app.command()
def main(
    config: str = typer.Option("configs/site.yaml", "--config", "-c", help="Path to site config file"),
    campaigns_config: str = typer.Option("configs/campaigns.yaml", "--campaigns", help="Path to campaigns config file"),
    out: str = typer.Option("output", "--out", "-o", help="Output directory"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Quiet mode (show only errors, suppress all other output)"),
    use_harness: bool = typer.Option(False, "--use-harness", help="Enable harness validation and ranking (Phase 1 MVP)"),
):
    """
    Generate campaign ads and landing pages.
    
    This command generates campaign variations (ads and landing pages) based on
    campaign configurations. It supports A/B testing and winner tracking.
    
    Examples:
        # Generate campaigns with default settings
        python -m src.pipeline.generate_campaigns
        
        # Generate to a specific output directory
        python -m src.pipeline.generate_campaigns --out output_test
        
        # Generate with verbose output
        python -m src.pipeline.generate_campaigns --verbose
        
        # Generate quietly (minimal output)
        python -m src.pipeline.generate_campaigns --quiet
    """
    # Configure logging to reduce output
    if quiet:
        logging.basicConfig(level=logging.ERROR, format='%(levelname)s: %(message)s')
    elif verbose:
        logging.basicConfig(level=logging.DEBUG, format='%(levelname)s: %(message)s')
    else:
        logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')
    
    start_time = time.time()
    
    # Load site config
    site_cfg = load_yaml(config)
    city = site_cfg["site"]["city"]
    areas = site_cfg["generation"]["areas"]
    seed = site_cfg["site"]["seed"]
    shops_count = int(site_cfg["generation"]["shops_count"])
    
    # Load trait and persona configs
    traits_cfg = load_yaml("configs/traits.yaml")
    personas_cfg = load_yaml("configs/personas.yaml")
    
    # Load phrase templates, sentence patterns, and SEO chips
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
        if phrase_templates and not validate_phrase_templates(phrase_templates):
            if quiet:
                print_error("phrase_templates.yaml validation failed, using fallback")
            else:
                print_warning("phrase_templates.yaml validation failed, using fallback")
            phrase_templates = None
        if sentence_patterns and not validate_sentence_patterns(sentence_patterns):
            if quiet:
                print_error("sentence_patterns.yaml validation failed, using fallback")
            else:
                print_warning("sentence_patterns.yaml validation failed, using fallback")
            sentence_patterns = None
        if seo_chips and not validate_seo_chips(seo_chips):
            if quiet:
                print_error("seo_chips.yaml validation failed, using fallback")
            else:
                print_warning("seo_chips.yaml validation failed, using fallback")
            seo_chips = None
    except Exception as e:
        if quiet:
            print_error(f"Could not load description configs: {e}")
        else:
            print_warning(f"Could not load description configs: {e}")
    
    # Load campaigns
    campaigns = load_campaigns(campaigns_config)
    # #region agent log
    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
        import json
        demo_campaign = next((c for c in campaigns if c.id == "rhythm_persuasion_demo"), None) if campaigns else None
        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H1", "location": f"{__file__}:1259", "message": "Campaigns loaded", "data": {"campaigns_count": len(campaigns), "campaign_ids": [c.id for c in campaigns], "demo_campaign_found": demo_campaign is not None, "demo_variations": demo_campaign.ab_test.variations_per_campaign if demo_campaign and demo_campaign.ab_test else None}, "timestamp": int(time.time() * 1000)}) + "\n")
    # #endregion
    if not campaigns:
        if not quiet:
            print_error(f"No campaigns found in {campaigns_config}")
        raise typer.Exit(code=1)
    
    # Load optimization metadata if present (from optimize_campaigns output)
    optimization_metadata: Dict[str, Dict[str, Any]] = {}
    try:
        campaigns_cfg_data = load_yaml(campaigns_config)
        if "_metadata" in campaigns_cfg_data and "optimization_metadata" in campaigns_cfg_data["_metadata"]:
            optimization_metadata = campaigns_cfg_data["_metadata"]["optimization_metadata"]
            if not quiet:
                print_info(f"Loaded optimization metadata for {len(optimization_metadata)} campaigns")
    except Exception:
        # Not an optimization config, that's fine
        pass
    
    # Load personas and traits
    trait_defs = _load_trait_defs(traits_cfg)
    personas_list = _load_personas(personas_cfg)
    personas_dict = {p.id: p for p in personas_list}
    
    # Validate campaign configs (C9.1)
    from src.config.campaign_loader import validate_campaign_config
    templates_dir = Path(site_cfg.get("paths", {}).get("templates_dir", "templates"))
    validation_errors = []
    for campaign in campaigns:
        errors = validate_campaign_config(campaign, personas_list, templates_dir)
        if errors:
            validation_errors.extend([f"Campaign '{campaign.id}': {e}" for e in errors])
    
    if validation_errors:
        if not quiet:
            for err in validation_errors:
                print_error(err)
        raise typer.Exit(code=1)
    
    # Create output directory
    out_dir = Path(out)
    campaigns_dir = out_dir / "campaigns"
    campaigns_dir.mkdir(parents=True, exist_ok=True)
    
    # Load previous manifest (if exists) to get winners for next iteration
    manifest_path = campaigns_dir / "campaign_manifest.json"
    previous_manifest = _load_previous_manifest(manifest_path)
    
    # Load winning keywords from previous manifest (C3, C6)
    winning_keywords = _load_winning_keywords(previous_manifest, campaigns_config)
    
    # Load keyword promotion config
    keyword_promotion_config = site_cfg.get("traffic_simulation", {}).get("keyword_promotion", {})
    
    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Output directory: {campaigns_dir}")
            if previous_manifest:
                print_info(f"Loaded previous manifest with {len(previous_manifest.campaigns)} campaigns")
            if winning_keywords:
                total_keywords = sum(len(kw) for kw in winning_keywords.values())
                print_info(f"Loaded {total_keywords} winning keywords for {len(winning_keywords)} personas")
        else:
            typer.echo(f"Output directory: {campaigns_dir}")
            if previous_manifest:
                typer.echo(f"Loaded previous manifest with {len(previous_manifest.campaigns)} campaigns")
            if winning_keywords:
                total_keywords = sum(len(kw) for kw in winning_keywords.values())
                typer.echo(f"Loaded {total_keywords} winning keywords for {len(winning_keywords)} personas")
    
    # Generate shops (needed for campaign selection)
    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Generating {shops_count} shops...")
        else:
            typer.echo(f"Generating {shops_count} shops...")
    
    shops = generate_shops(
        city=city,
        areas=areas,
        n=shops_count,
        seed=seed,
        phrase_templates=phrase_templates,
        sentence_patterns=sentence_patterns
    )
    
    if not quiet:
        if CLI_ENHANCED:
            print_success(f"Generated {len(shops)} shops")
        else:
            typer.echo(f"Generated {len(shops)} shops")
    
    # Initialize template environment
    templates_dir = site_cfg.get("paths", {}).get("templates_dir", "templates")
    env = make_env(templates_dir)
    
    # Initialize RNG for deterministic selection
    rng = Random(seed)
    
    # Generate campaigns
    manifest_entries: List[CampaignManifestEntry] = []
    
    # Initialize harness if enabled (Phase 1 MVP)
    if use_harness:
        if HARNESS_AVAILABLE:
            if not quiet:
                print_info("Harness validation enabled (Phase 1 MVP)")
        else:
            print_warning("Harness requested but not available (harness module not found), continuing without harness")
            use_harness = False
    
    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Processing {len(campaigns)} campaigns...")
        else:
            typer.echo(f"Processing {len(campaigns)} campaigns...")
    
    for campaign in campaigns:
        # #region agent log
        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
            import json
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:1075", "message": "Campaign processing start", "data": {"campaign_id": campaign.id, "campaign_name": campaign.name, "campaign_type": campaign.campaign_type, "persona_id": campaign.persona_id}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        
        if not quiet:
            if CLI_ENHANCED:
                print_info(f"Processing campaign: {campaign.name} ({campaign.id})")
            else:
                typer.echo(f"Processing campaign: {campaign.name} ({campaign.id})")
        
        # Get persona
        persona = personas_dict.get(campaign.persona_id)
        if not persona:
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H5", "location": f"{__file__}:1087", "message": "Campaign skipped - persona not found", "data": {"campaign_id": campaign.id, "persona_id": campaign.persona_id}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            if not quiet:
                print_error(f"Persona '{campaign.persona_id}' not found for campaign '{campaign.id}'")
            continue
        
        # Select shops/items for campaign
        selected_shops: List[Tuple[Shop, float]] = []
        selected_items: List[Tuple[Any, Shop, float]] = []
        
        if campaign.campaign_type in ("shop_promotion", "mixed"):
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H2", "location": f"{__file__}:{1405}", "message": "Selecting shops for campaign", "data": {"campaign_id": campaign.id, "campaign_type": campaign.campaign_type, "total_shops": len(shops), "min_score": campaign.selection.min_score, "top_n": campaign.selection.top_n, "filters": campaign.selection.filters}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            selected_shops = select_shops_for_campaign(campaign, shops, persona, rng)
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H2", "location": f"{__file__}:{1407}", "message": "Shop selection completed", "data": {"campaign_id": campaign.id, "selected_count": len(selected_shops), "shop_names": [s[0].name for s in selected_shops[:3]] if selected_shops else []}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            if not selected_shops:
                # In quiet mode, only show errors for critical issues
                if quiet:
                    print_error(f"No shops selected for campaign '{campaign.id}' - campaign skipped")
                elif not quiet:
                    # Debug: Show why no shops were selected
                    from src.scoring.score import score_shop_for_persona
                    from src.pipeline.campaign_selector import _apply_shop_filters
                    
                    filtered_shops = _apply_shop_filters(shops, campaign.selection.filters)
                    if not filtered_shops:
                        print_warning(f"No shops passed filters for campaign '{campaign.id}' (filters: {campaign.selection.filters})")
                    else:
                        # Score a few shops to show what scores we're getting
                        sample_scores = []
                        for shop in filtered_shops[:5]:  # Check first 5
                            score = score_shop_for_persona(persona, shop)
                            sample_scores.append((shop.name, score))
                        
                        max_score = max(score for _, score in sample_scores) if sample_scores else 0
                        print_warning(
                            f"No shops selected for campaign '{campaign.id}': "
                            f"min_score={campaign.selection.min_score}, "
                            f"max_shop_score={max_score:.1f}, "
                            f"filtered_shops={len(filtered_shops)}"
                        )
                        if verbose and sample_scores:
                            for shop_name, score in sample_scores:
                                print_info(f"  Sample: {shop_name} = {score:.1f}")
        
        if campaign.campaign_type in ("item_promotion", "mixed"):
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                item_selection_data = {"min_item_score": campaign.item_selection.min_item_score if campaign.item_selection else None, "items_per_shop": campaign.item_selection.items_per_shop if campaign.item_selection else None, "prefer_signature": campaign.item_selection.prefer_signature if campaign.item_selection else None} if campaign.item_selection else {}
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H2", "location": f"{__file__}:{1437}", "message": "Selecting items for campaign", "data": {"campaign_id": campaign.id, "campaign_type": campaign.campaign_type, "selected_shops_count": len(selected_shops), **item_selection_data}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            selected_items = select_items_for_campaign(
                campaign, shops, selected_shops if campaign.campaign_type == "mixed" else None, persona, rng
            )
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H2", "location": f"{__file__}:{1441}", "message": "Item selection completed", "data": {"campaign_id": campaign.id, "selected_count": len(selected_items), "item_names": [i[0].name if hasattr(i[0], 'name') else str(i[0]) for i in selected_items[:3]] if selected_items else []}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            if not selected_items and campaign.campaign_type == "item_promotion":
                if quiet:
                    print_error(f"No items selected for campaign '{campaign.id}' - campaign skipped")
                else:
                    print_warning(
                        f"No items selected for campaign '{campaign.id}': "
                        f"min_score={campaign.selection.min_score}, "
                        f"top_n={campaign.selection.top_n}"
                    )
        
        if not selected_shops and not selected_items:
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H5", "location": f"{__file__}:1139", "message": "Campaign skipped - no shops/items", "data": {"campaign_id": campaign.id, "selected_shops_count": len(selected_shops), "selected_items_count": len(selected_items)}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            if quiet:
                print_error(f"No shops/items selected for campaign '{campaign.id}' - campaign skipped")
            else:
                print_warning(f"No shops/items selected for campaign '{campaign.id}'")
            continue
        
        # Generate ad variations (C6.2)
        # #region agent log
        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
            import json
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:{1463}", "message": "Starting ad generation", "data": {"campaign_id": campaign.id, "selected_shops": len(selected_shops), "selected_items": len(selected_items), "variations_per_campaign": campaign.ab_test.variations_per_campaign if campaign.ab_test.enabled else 1}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        try:
            ad_variations = _generate_ad_variations(
                campaign=campaign,
                persona=persona,
                selected_shops=selected_shops,
                selected_items=selected_items,
                env=env,
                campaigns_dir=campaigns_dir,
                city=city,
                phrase_templates=phrase_templates,
                sentence_patterns=sentence_patterns,
                seo_chips=seo_chips,
                trait_defs=trait_defs,
                rng=rng,
                winning_keywords=winning_keywords,
                keyword_promotion_config=keyword_promotion_config,
                quiet=quiet,
                use_harness=use_harness
            )
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:1147", "message": "Ad variations generated", "data": {"campaign_id": campaign.id, "ad_variations_count": len(ad_variations)}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
        except Exception as e:
            # #region agent log
            import traceback
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                tb_str = traceback.format_exc()
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:1155", "message": "Ad variations generation failed", "data": {"campaign_id": campaign.id, "error": str(e), "error_type": type(e).__name__, "traceback": tb_str}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            if not quiet:
                print_error(f"Failed to generate ad variations for campaign '{campaign.id}': {e}")
            ad_variations = []
        
        # Generate landing page variations (C6.3)
        # #region agent log
        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
            import json
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H3", "location": f"{__file__}:{1527}", "message": "Starting landing page generation", "data": {"campaign_id": campaign.id, "ad_variations_count": len(ad_variations)}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        try:
            landing_variations = _generate_landing_page_variations(
                campaign=campaign,
                persona=persona,
                selected_shops=selected_shops,
                selected_items=selected_items,
                env=env,
                campaigns_dir=campaigns_dir,
                city=city,
                phrase_templates=phrase_templates,
                sentence_patterns=sentence_patterns,
                seo_chips=seo_chips,
                trait_defs=trait_defs,
                rng=rng,
                winning_keywords=winning_keywords,
                keyword_promotion_config=keyword_promotion_config,
                quiet=quiet,
                use_harness=use_harness
            )
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:1175", "message": "Landing page variations generated", "data": {"campaign_id": campaign.id, "landing_variations_count": len(landing_variations)}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
        except Exception as e:
            # #region agent log
            import traceback
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                tb_str = traceback.format_exc()
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:1183", "message": "Landing page variations generation failed", "data": {"campaign_id": campaign.id, "error": str(e), "error_type": type(e).__name__, "traceback": tb_str}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            if not quiet:
                print_error(f"Failed to generate landing page variations for campaign '{campaign.id}': {e}")
            landing_variations = []
        
        # Create manifest entry
        selection_scores: Dict[str, float] = {}
        for shop, score in selected_shops:
            selection_scores[shop.place_id] = score
        for item, shop, score in selected_items:
            # #region agent log
            with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                import json
                f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H2", "location": f"{__file__}:1188", "message": "Creating selection score entry", "data": {"item_type": type(item).__name__, "item_is_none": item is None, "item_has_id": hasattr(item, "id") if item else False, "campaign_id": campaign.id}, "timestamp": int(time.time() * 1000)}) + "\n")
            # #endregion
            if item is None:
                # #region agent log
                with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
                    import json
                    f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H2", "location": f"{__file__}:1195", "message": "Item is None when creating selection score - skipping", "data": {"campaign_id": campaign.id}, "timestamp": int(time.time() * 1000)}) + "\n")
                # #endregion
                continue
            item_id = item.id if hasattr(item, "id") else (item.get("id") if isinstance(item, dict) else str(item))
            selection_scores[f"{shop.place_id}:{item_id}"] = score
        
        # Get winner from previous manifest (C7.4)
        # Only get winners from active (non-archived) campaigns
        # New campaigns should start fresh without winners
        winner_variation_id = _get_winner_variation_id(campaign.id, previous_manifest)
        
        # #region agent log
        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
            import json
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H7", "location": f"{__file__}:1408", "message": "Checking for previous winner", "data": {"campaign_id": campaign.id, "winner_variation_id": winner_variation_id, "has_previous_manifest": previous_manifest is not None}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        
        # Apply winner status to variations (only if winner found from active campaign)
        ad_variations = _apply_winner_to_variations(ad_variations, winner_variation_id)
        landing_variations = _apply_winner_to_variations(landing_variations, winner_variation_id)
        
        # #region agent log
        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
            import json
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:1198", "message": "Creating manifest entry", "data": {"campaign_id": campaign.id, "ad_variations_count": len(ad_variations), "landing_variations_count": len(landing_variations), "selected_items_count": len(selected_items)}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        
        # Build selected_items list safely
        safe_selected_items = []
        for item, shop, score in selected_items:
            if item is None:
                continue
            item_id = item.id if hasattr(item, "id") else (item.get("id") if isinstance(item, dict) else str(item))
            item_name = item.name if hasattr(item, "name") else (item.get("name") if isinstance(item, dict) else str(item))
            safe_selected_items.append({"id": item_id, "name": item_name, "shop": shop.name, "score": score})
        
        # Build keyword history and lineage if this is an optimization campaign
        keyword_history: Optional[KeywordHistory] = None
        lineage: Optional[CampaignLineage] = None
        
        if campaign.id in optimization_metadata:
            meta = optimization_metadata[campaign.id]
            
            # Create keyword history
            keyword_history = KeywordHistory(
                original_keyword=meta.get("original_keyword", campaign.target_keyword),
                winning_keyword=meta.get("winning_keyword"),
                added_keywords=meta.get("added_keywords", []),
                optimization_round=meta.get("optimization_round", 1)
            )
            
            # Create lineage
            parent_id = meta.get("parent_campaign_id")
            if parent_id:
                # Get lineage_path from metadata (path up to parent, not including new campaign)
                # get_campaign_lineage will append the current campaign_id when displaying
                base_lineage_path = meta.get("lineage_path", [parent_id])
                # Don't include current campaign ID - get_campaign_lineage adds it automatically
                lineage_path = base_lineage_path
                lineage = CampaignLineage(
                    parent_campaign_id=parent_id,
                    optimization_round=meta.get("optimization_round", 1),
                    optimization_date=datetime.now().isoformat(),
                    optimization_reason="traffic_simulation_winners",
                    lineage_path=lineage_path
                )
        else:
            # Base campaign - initialize keyword history with original keyword
            keyword_history = KeywordHistory(
                original_keyword=campaign.target_keyword,
                optimization_round=0
            )
        
        # Collect and aggregate warnings if harness was used (Phase 3)
        warning_count = 0
        warning_score = 1.0
        warnings_by_family: Dict[str, int] = {}
        warnings_by_severity: Dict[str, int] = {}
        
        if use_harness and HARNESS_AVAILABLE:
            try:
                # Collect warnings from all variations (stored during generation)
                all_warnings = []
                # Note: Warnings are collected during harness validation in integration.py
                # For now, we'll aggregate from the variations if they have warning data
                # In a full implementation, we'd store warnings in variation metadata
                
                # Try to get harness instance and aggregate
                if Harness:
                    harness = Harness()
                    # Create dummy blocks from variations for aggregation
                    from src.harness.types import DraftBlock
                    dummy_blocks = []
                    for variation in ad_variations + landing_variations:
                        if variation.headline:
                            dummy_blocks.append(DraftBlock(
                                block_id=f"{variation.variation_id}_headline",
                                block_type="headline",
                                text=variation.headline,
                                keyword_tags=[campaign.target_keyword]
                            ))
                        if variation.cta_text:
                            dummy_blocks.append(DraftBlock(
                                block_id=f"{variation.variation_id}_cta",
                                block_type="cta",
                                text=variation.cta_text,
                                keyword_tags=[campaign.target_keyword]
                            ))
                    
                    if dummy_blocks:
                        # Validate to get warnings
                        all_warnings = harness.validate(dummy_blocks, persona_id=campaign.persona_id)
                        
                        # Aggregate warnings
                        if all_warnings and WarningReport:
                            warning_report = harness.aggregate_warnings(dummy_blocks, all_warnings)
                            warning_count = warning_report.total_warnings
                            warning_score = warning_report.overall_score
                            warnings_by_family = warning_report.warnings_by_family
                            warnings_by_severity = warning_report.warnings_by_severity
                            
                            # Log warnings to audit system (Phase 3)
                            try:
                                from src.admin.audit import get_audit_logger
                                audit_logger = get_audit_logger()
                                audit_logger.log_harness_warnings(
                                    campaign_id=campaign.id,
                                    variation_id="all",
                                    warning_count=warning_count,
                                    warning_score=warning_score,
                                    warnings_by_family=warnings_by_family,
                                    warnings_by_severity=warnings_by_severity
                                )
                            except Exception as e:
                                logging.warning(f"Could not log harness warnings: {e}")
            except Exception as e:
                logging.warning(f"Could not aggregate harness warnings: {e}")
        
        # Only set winner_variation_id if we actually found a winner from an active campaign
        # New campaigns should have None for winner fields
        manifest_entry = CampaignManifestEntry(
            campaign_id=campaign.id,
            campaign_name=campaign.name,
            persona_id=campaign.persona_id,
            campaign_type=campaign.campaign_type,
            generation_date=datetime.now().isoformat(),
            selected_shops=[{"place_id": shop.place_id, "name": shop.name, "score": score} for shop, score in selected_shops],
            selected_items=safe_selected_items,
            variations=ad_variations + landing_variations,
            selection_method=campaign.selection.method,
            selection_scores=selection_scores,
            winner_variation_id=winner_variation_id,  # Will be None for new campaigns
            winner_ad_variation_id=None,  # Only set by traffic simulation
            winner_landing_variation_id=None,  # Only set by traffic simulation
            keyword_history=keyword_history,
            lineage=lineage,
            # Phase 3: Harness warnings
            warning_count=warning_count,
            warning_score=warning_score,
            warnings_by_family=warnings_by_family,
            warnings_by_severity=warnings_by_severity
        )
        
        # #region agent log
        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
            import json
            winners_in_variations = sum(1 for v in manifest_entry.variations if v.is_winner)
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H7", "location": f"{__file__}:1479", "message": "Manifest entry created", "data": {"campaign_id": campaign.id, "winner_variation_id": winner_variation_id, "winners_in_variations": winners_in_variations, "total_variations": len(manifest_entry.variations)}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        
        manifest_entries.append(manifest_entry)
        
        # #region agent log
        with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
            import json
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H4", "location": f"{__file__}:1225", "message": "Manifest entry added", "data": {"campaign_id": campaign.id, "total_manifest_entries": len(manifest_entries)}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
    
    # Archive previous optimization round campaigns when creating new optimization rounds
    # This ensures traffic simulation and winners only focus on the latest round
    personas_with_new_optimizations: set[str] = set()
    if optimization_metadata and previous_manifest:
        # Find personas that are getting new optimization campaigns
        for campaign in campaigns:
            if campaign.id in optimization_metadata:
                meta = optimization_metadata[campaign.id]
                if meta.get("optimization_round", 0) > 0:  # This is an optimization campaign
                    personas_with_new_optimizations.add(campaign.persona_id)
        
        # Archive all previous optimization rounds (round > 0) for these personas
        for persona_id in personas_with_new_optimizations:
            for prev_entry in previous_manifest.campaigns:
                if (prev_entry.persona_id == persona_id 
                    and not prev_entry.is_archived
                    and prev_entry.lineage 
                    and prev_entry.lineage.optimization_round > 0):
                    # Archive previous optimization rounds (but not base campaigns with round 0)
                    prev_entry.is_archived = True
                    prev_entry.archived_at = datetime.now().isoformat()
                    prev_entry.archive_reason = f"Archived automatically when creating new optimization round for persona {persona_id}"
                    if not quiet:
                        print_info(f"Archived previous optimization campaign: {prev_entry.campaign_id} (Round {prev_entry.lineage.optimization_round})")
    
    # Merge with previous manifest to preserve archived campaigns and maintain lineage
    all_campaigns = manifest_entries.copy()
    
    if previous_manifest:
        # Add previous campaigns that aren't being regenerated (including newly archived ones)
        existing_ids = {e.campaign_id for e in manifest_entries}
        for prev_entry in previous_manifest.campaigns:
            if prev_entry.campaign_id not in existing_ids:
                # Preserve archived campaigns and parent campaigns for lineage
                all_campaigns.append(prev_entry)
    
    # Create manifest with all campaigns (new + preserved from previous)
    manifest = CampaignManifest(
        version="1.0",
        generated_at=datetime.now().isoformat(),
        campaigns=all_campaigns
    )
    
    # #region agent log
    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
        import json
        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H5", "location": f"{__file__}:1222", "message": "Writing manifest", "data": {"manifest_path": str(manifest_path), "campaigns_count": len(manifest_entries), "total_campaigns_processed": len(campaigns)}, "timestamp": int(time.time() * 1000)}) + "\n")
    # #endregion
    
    # Write manifest
    manifest_path.write_text(
        json.dumps(manifest.model_dump(mode="json"), indent=2),
        encoding="utf-8"
    )
    
    # #region agent log
    with open(Path(__file__).parent.parent.parent / ".cursor" / "debug.log", "a", encoding="utf-8") as f:
        import json
        f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H5", "location": f"{__file__}:1230", "message": "Manifest written", "data": {"manifest_path": str(manifest_path), "file_exists": manifest_path.exists()}, "timestamp": int(time.time() * 1000)}) + "\n")
    # #endregion
    
    # Generate sitemap with campaign landing pages (C8.2)
    from src.seo.urls import campaign_landing_url
    from src.seo.sitemap import build_sitemap
    
    campaign_urls = []
    for entry in manifest_entries:
        # Add landing page URLs (exclude ad variations from sitemap)
        for variation in entry.variations:
            if variation.variation_id.startswith("landing_"):
                url = campaign_landing_url(entry.campaign_id, variation.variation_id)
                campaign_urls.append(url)
    
    if campaign_urls:
        # Check if sitemap exists, if so, read and merge
        sitemap_path = out_dir / "sitemap.xml"
        base_url = site_cfg["site"]["base_url"]
        
        existing_urls = []
        if sitemap_path.exists():
            try:
                # Parse existing sitemap to extract URLs
                from xml.etree.ElementTree import parse
                tree = parse(sitemap_path)
                root = tree.getroot()
                for url_elem in root.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
                    url_text = url_elem.text
                    if url_text and url_text.startswith(base_url):
                        # Extract path from full URL
                        path = url_text.replace(base_url.rstrip("/"), "")
                        existing_urls.append(path)
            except Exception as e:
                if quiet:
                    print_error(f"Could not parse existing sitemap: {e}, creating new one")
                else:
                    print_warning(f"Could not parse existing sitemap: {e}, creating new one")
        
        # Combine existing URLs with campaign URLs (deduplicate)
        all_urls = list(set(existing_urls + campaign_urls))
        sitemap_xml = build_sitemap(base_url, all_urls)
        sitemap_path.write_text(sitemap_xml, encoding="utf-8")
        
        if not quiet:
            if CLI_ENHANCED:
                print_info(f"Updated sitemap with {len(campaign_urls)} campaign landing pages")
            else:
                typer.echo(f"Updated sitemap with {len(campaign_urls)} campaign landing pages")
    
    # Log campaign generation to audit log
    try:
        from src.admin.audit import get_audit_logger
        audit_logger = get_audit_logger()
        total_variations = sum(len(e.variations) for e in manifest_entries)
        audit_logger.log_campaign_generation(
            campaign_count=len(manifest_entries),
            output_dir=str(campaigns_dir),
            config_path=campaigns_config,
            metadata={
                'total_variations': total_variations,
                'personas': list(set(e.persona_id for e in manifest_entries)),
                'elapsed_time': time.time() - start_time
            }
        )
    except Exception:
        pass  # Don't fail if audit logging fails
    
    if not quiet:
        elapsed = time.time() - start_time
        if CLI_ENHANCED:
            print_success(f"Generated {len(manifest_entries)} campaigns in {elapsed:.2f}s")
            print_info(f"Manifest written to: {manifest_path}")
        else:
            typer.echo(f"Generated {len(manifest_entries)} campaigns in {elapsed:.2f}s")
            typer.echo(f"Manifest written to: {manifest_path}")


if __name__ == "__main__":
    app()
