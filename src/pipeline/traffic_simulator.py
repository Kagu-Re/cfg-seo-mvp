"""
Traffic simulation for campaign A/B testing.
Simulates user interactions (impressions, clicks, conversions) to determine winners.
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional
from random import Random
from pathlib import Path
import json
from datetime import datetime

from src.schema.campaign_models import CampaignManifest, CampaignManifestEntry, CampaignVariation


def simulate_traffic(
    manifest: CampaignManifest,
    traffic_config: Dict[str, Any],
    seed: int = 1337
) -> Dict[str, Dict[str, float]]:
    """
    Simulate traffic for all campaign variations.
    
    Args:
        manifest: Campaign manifest with all variations
        traffic_config: Traffic simulation configuration
        seed: Random seed for deterministic simulation
    
    Returns:
        Dict mapping variation_id -> metrics {
            "impressions": float,
            "ad_clicks": float,
            "cta_clicks": float,
            "total_clicks": float,
            "conversions": float,
            "ad_ctr": float,
            "landing_ctr": float,
            "conversion_rate": float
        }
    """
    rng = Random(seed)
    metrics: Dict[str, Dict[str, float]] = {}
    
    # Get config values with defaults
    base_impressions = traffic_config.get("impressions_per_variation", 1000)
    variance = traffic_config.get("impressions_variance", 0.2)
    ad_ctr_config = traffic_config.get("ad_ctr", {})
    landing_ctr_config = traffic_config.get("landing_ctr", {})
    conversion_config = traffic_config.get("conversion_rate", {})
    
    # Only process active (non-archived) campaigns
    active_campaigns = [entry for entry in manifest.campaigns if not entry.is_archived]
    
    for entry in active_campaigns:
        for variation in entry.variations:
            variation_id = variation.variation_id
            
            # Determine variation type (ad or landing)
            is_ad = variation_id.startswith("ad_")
            is_landing = variation_id.startswith("landing_")
            
            # Generate impressions with variance
            impressions = base_impressions * (1.0 + rng.uniform(-variance, variance))
            impressions = max(100, int(impressions))  # Ensure minimum sample size
            
            # Simulate ad clicks (if this is an ad)
            ad_clicks = 0.0
            if is_ad:
                # Use uniform distribution within CTR range
                ctr_mean = ad_ctr_config.get("mean", 0.025)
                ctr_min = ad_ctr_config.get("min", 0.01)
                ctr_max = ad_ctr_config.get("max", 0.05)
                
                # Generate CTR with some variation based on variation type
                base_ctr = rng.uniform(ctr_min, ctr_max)
                # Add small boost for certain variation types
                if "headline_focus" in variation.variation_type:
                    base_ctr *= 1.1  # Headline focus performs slightly better
                elif "social_proof" in variation.variation_type:
                    base_ctr *= 1.05  # Social proof performs slightly better
                
                ad_clicks = impressions * base_ctr
                ad_clicks = max(0, int(ad_clicks))
            
            # Simulate landing page CTA clicks (if this is a landing page or if ad was clicked)
            cta_clicks = 0.0
            if is_landing:
                # Landing pages get direct traffic + traffic from ads
                landing_impressions = impressions + ad_clicks
                ctr_mean = landing_ctr_config.get("mean", 0.04)
                ctr_min = landing_ctr_config.get("min", 0.02)
                ctr_max = landing_ctr_config.get("max", 0.08)
                
                base_ctr = rng.uniform(ctr_min, ctr_max)
                # Variation type modifiers
                if "social_proof" in variation.variation_type:
                    base_ctr *= 1.15  # Social proof performs better on landing pages
                
                cta_clicks = landing_impressions * base_ctr
                cta_clicks = max(0, int(cta_clicks))
            elif is_ad and ad_clicks > 0:
                # Ads that get clicks also generate some CTA clicks (users clicking through)
                # Assume 60-80% of ad clickers also click CTA
                cta_click_rate = rng.uniform(0.6, 0.8)
                cta_clicks = ad_clicks * cta_click_rate
                cta_clicks = max(0, int(cta_clicks))
            
            total_clicks = ad_clicks + cta_clicks
            
            # Simulate conversions
            conversions = 0.0
            if total_clicks > 0:
                conv_min = conversion_config.get("min", 0.005)
                conv_max = conversion_config.get("max", 0.03)
                conv_mean = conversion_config.get("mean", 0.015)
                
                # Use uniform distribution
                conversion_rate = rng.uniform(conv_min, conv_max)
                conversions = total_clicks * conversion_rate
                conversions = max(0, int(conversions))
            
            # Calculate rates
            ad_ctr = (ad_clicks / impressions) if impressions > 0 else 0.0
            landing_ctr = (cta_clicks / (impressions + ad_clicks)) if (impressions + ad_clicks) > 0 else 0.0
            conversion_rate = (conversions / total_clicks) if total_clicks > 0 else 0.0
            
            metrics[variation_id] = {
                "impressions": float(impressions),
                "ad_clicks": float(ad_clicks),
                "cta_clicks": float(cta_clicks),
                "total_clicks": float(total_clicks),
                "conversions": float(conversions),
                "ad_ctr": ad_ctr,
                "landing_ctr": landing_ctr,
                "conversion_rate": conversion_rate
            }
    
    return metrics


def _extract_base_variation_id(variation_id: str) -> tuple[str, str]:
    """
    Extract base variation ID for pairing ads with landing pages.
    
    Examples:
        ad_000_headline_focus_shop_NS-0129 -> (ad_000_headline_focus, shop_NS-0129)
        landing_000_headline_focus -> (landing_000_headline_focus, )
        ad_001_cta_style_item_unique-2 -> (ad_001_cta_style, item_unique-2)
    
    Returns:
        Tuple of (base_id, suffix) where base_id can be used for pairing
    """
    # Remove shop/item suffixes for pairing
    if "_shop_" in variation_id:
        base, suffix = variation_id.rsplit("_shop_", 1)
        return (base, f"_shop_{suffix}")
    elif "_item_" in variation_id:
        base, suffix = variation_id.rsplit("_item_", 1)
        return (base, f"_item_{suffix}")
    else:
        return (variation_id, "")


def _pair_ad_with_landing(ad_var: CampaignVariation, landing_var: CampaignVariation) -> bool:
    """
    Check if an ad variation pairs with a landing page variation.
    
    Pairs match by:
    - Same variation_type
    - Same var_idx (extracted from variation_id: ad_000_* pairs with landing_000_*)
    """
    if not ad_var.variation_id.startswith("ad_") or not landing_var.variation_id.startswith("landing_"):
        return False
    
    # Extract var_idx and variation_type from ad
    ad_parts = ad_var.variation_id.split("_")
    if len(ad_parts) < 3:
        return False
    
    ad_var_idx = ad_parts[1]  # e.g., "000"
    ad_type = "_".join(ad_parts[2:]).split("_shop_")[0].split("_item_")[0]  # Remove shop/item suffix
    
    # Extract var_idx and variation_type from landing
    landing_parts = landing_var.variation_id.split("_")
    if len(landing_parts) < 3:
        return False
    
    landing_var_idx = landing_parts[1]  # e.g., "000"
    landing_type = "_".join(landing_parts[2:])
    
    # Match if same var_idx and variation_type
    return ad_var_idx == landing_var_idx and ad_type == landing_type


def determine_winners(
    metrics: Dict[str, Dict[str, float]],
    manifest: CampaignManifest,
    traffic_config: Dict[str, Any]
) -> Dict[str, Dict[str, str]]:
    """
    Determine winners for each campaign based on ad-landing page pair performance.
    Evaluates the full campaign cycle: ad impression -> ad click -> landing view -> CTA click -> conversion.
    
    Args:
        metrics: Variation metrics from simulate_traffic
        manifest: Campaign manifest
        traffic_config: Traffic simulation configuration
    
    Returns:
        Dict mapping campaign_id -> {
            'ad_variation_id': str,
            'landing_variation_id': str,
            'combined_score': float
        }
    """
    winners: Dict[str, Dict[str, str]] = {}
    min_sample_size = traffic_config.get("min_sample_size", 100)
    criteria = traffic_config.get("winner_criteria", "total_clicks")
    weights = traffic_config.get("combined_score_weights", {})
    
    # Group variations by campaign (only active campaigns)
    campaign_variations: Dict[str, List[CampaignVariation]] = {}
    for entry in manifest.campaigns:
        # Only include active (non-archived) campaigns in winner determination
        if not entry.is_archived:
            campaign_variations[entry.campaign_id] = entry.variations
    
    for campaign_id, variations in campaign_variations.items():
        # Separate ads and landing pages
        ads = [v for v in variations if v.variation_id.startswith("ad_")]
        landings = [v for v in variations if v.variation_id.startswith("landing_")]
        
        if not ads or not landings:
            # Need both ads and landing pages to evaluate pairs
            continue
        
        # Find all ad-landing pairs
        pairs = []
        for ad_var in ads:
            for landing_var in landings:
                if _pair_ad_with_landing(ad_var, landing_var):
                    ad_metrics = metrics.get(ad_var.variation_id, {})
                    landing_metrics = metrics.get(landing_var.variation_id, {})
                    
                    # Check minimum sample size
                    ad_impressions = ad_metrics.get("impressions", 0)
                    if ad_impressions < min_sample_size:
                        continue
                    
                    pairs.append((ad_var, landing_var, ad_metrics, landing_metrics))
        
        if not pairs:
            # No valid pairs found
            continue
        
        # Calculate combined metrics for each pair
        def calculate_pair_score(ad_metrics: Dict[str, float], landing_metrics: Dict[str, float]) -> float:
            """Calculate combined score for an ad-landing pair."""
            # Full funnel metrics
            ad_impressions = ad_metrics.get("impressions", 0)
            ad_clicks = ad_metrics.get("ad_clicks", 0)
            landing_impressions = landing_metrics.get("impressions", 0)  # Includes traffic from ad clicks
            cta_clicks = landing_metrics.get("cta_clicks", 0)
            conversions = landing_metrics.get("conversions", 0)  # Conversions happen on landing page
            
            # Calculate rates
            ad_ctr = ad_metrics.get("ad_ctr", 0)
            landing_ctr = landing_metrics.get("landing_ctr", 0)
            conversion_rate = landing_metrics.get("conversion_rate", 0)
            
            # Full funnel conversion: ad impression -> conversion
            full_funnel_conversion_rate = (conversions / ad_impressions) if ad_impressions > 0 else 0
            
            if criteria == "total_clicks":
                # Total clicks through the funnel
                return ad_clicks + cta_clicks
            elif criteria == "ctr":
                # Combined CTR (weighted)
                return (ad_ctr * 0.4 + landing_ctr * 0.6)  # Landing CTR weighted higher
            elif criteria == "conversion_rate":
                # Full funnel conversion rate
                return full_funnel_conversion_rate
            elif criteria == "combined":
                # Combined score using weights
                score = 0.0
                score += (ad_clicks + cta_clicks) * weights.get("total_clicks", 0.3)
                score += ad_ctr * 100 * weights.get("ad_ctr", 0.2)
                score += landing_ctr * 100 * weights.get("landing_ctr", 0.2)
                score += full_funnel_conversion_rate * 100 * weights.get("conversion_rate", 0.3)
                return score
            else:
                # Default: total clicks
                return ad_clicks + cta_clicks
        
        # Find best performing pair
        scored_pairs = [
            (ad_var, landing_var, calculate_pair_score(ad_metrics, landing_metrics))
            for ad_var, landing_var, ad_metrics, landing_metrics in pairs
        ]
        
        if scored_pairs:
            best_pair = max(scored_pairs, key=lambda x: x[2])
            winners[campaign_id] = {
                'ad_variation_id': best_pair[0].variation_id,
                'landing_variation_id': best_pair[1].variation_id,
                'combined_score': best_pair[2]
            }
    
    return winners


def extract_winning_keywords(
    manifest: CampaignManifest,
    winners: Dict[str, Dict[str, str]],
    campaigns_config_path: str = "configs/campaigns.yaml"
) -> Dict[str, List[str]]:
    """
    Extract winning keywords from winning ad-landing pairs.
    
    Args:
        manifest: Campaign manifest
        winners: Dict of campaign_id -> {'ad_variation_id': str, 'landing_variation_id': str, 'combined_score': float}
        campaigns_config_path: Path to campaigns config (to get target_keywords)
    
    Returns:
        Dict mapping persona_id -> list of winning keywords
    """
    winning_keywords: Dict[str, List[str]] = {}
    
    # Load campaigns to get target keywords
    from src.config.campaign_loader import load_campaigns
    campaigns = load_campaigns(campaigns_config_path)
    campaign_dict = {c.id: c for c in campaigns}
    
    for entry in manifest.campaigns:
        if entry.campaign_id not in winners:
            continue
        
        winner_info = winners[entry.campaign_id]
        # Use landing page variation as primary (conversions happen there)
        winner_id = winner_info.get('landing_variation_id') or winner_info.get('ad_variation_id')
        campaign = campaign_dict.get(entry.campaign_id)
        
        if not campaign:
            continue
        
        persona_id = entry.persona_id
        
        # Extract target keyword from campaign
        target_keyword = campaign.target_keyword
        
        # Initialize persona list if needed
        if persona_id not in winning_keywords:
            winning_keywords[persona_id] = []
        
        # Add target keyword if not already present
        if target_keyword not in winning_keywords[persona_id]:
            winning_keywords[persona_id].append(target_keyword)
        
        # Try to extract additional keywords from winning variations
        # Find the winning ad and landing variations to extract keywords
        for variation in entry.variations:
            if variation.variation_id == winner_id or variation.variation_id == winner_info.get('ad_variation_id'):
                # Could extract keywords from headline/content here
                # For now, we use the campaign target_keyword
                break
    
    return winning_keywords


def update_manifest_with_winners(
    manifest: CampaignManifest,
    metrics: Dict[str, Dict[str, float]],
    winners: Dict[str, Dict[str, str]],
    manifest_path: Path
) -> CampaignManifest:
    """
    Update manifest with winner information and metrics.
    
    Args:
        manifest: Campaign manifest to update
        metrics: Variation metrics
        winners: Dict of campaign_id -> {'ad_variation_id': str, 'landing_variation_id': str, 'combined_score': float}
        manifest_path: Path to save updated manifest
    
    Returns:
        Updated CampaignManifest
    """
    # Update variations with metrics and winner flags (only for active campaigns)
    # Note: We update ALL campaigns in manifest to preserve metrics, but only determine winners for active ones
    for entry in manifest.campaigns:
        winner_info = winners.get(entry.campaign_id)
        
        if winner_info:
            winner_ad_id = winner_info.get('ad_variation_id')
            winner_landing_id = winner_info.get('landing_variation_id')
        else:
            winner_ad_id = None
            winner_landing_id = None
        
        # #region agent log
        import time
        from pathlib import Path
        log_path = Path(__file__).parent.parent.parent / ".cursor" / "debug.log"
        with open(log_path, "a", encoding="utf-8") as f:
            import json
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H8", "location": f"{__file__}:384", "message": "Updating winners for campaign", "data": {"campaign_id": entry.campaign_id, "winner_ad_id": winner_ad_id, "winner_landing_id": winner_landing_id, "total_variations": len(entry.variations)}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        
        # First, clear ALL winner flags to prevent multiple winners
        for variation in entry.variations:
            variation.is_winner = False
        
        # Track which variation IDs we've already marked as winners to prevent duplicates
        winners_marked = set()
        
        # Then set winner flags only for the winning pair
        winners_set = 0
        for variation in entry.variations:
            # Add metrics
            variation_metrics = metrics.get(variation.variation_id, {})
            variation.metrics = variation_metrics
            
            # Set winner flag (both ad and landing in the winning pair are winners)
            # Only mark if we haven't already marked this variation_id (prevent duplicates)
            if winner_ad_id and variation.variation_id == winner_ad_id and variation.variation_id not in winners_marked:
                variation.is_winner = True
                winners_marked.add(variation.variation_id)
                winners_set += 1
            elif winner_landing_id and variation.variation_id == winner_landing_id and variation.variation_id not in winners_marked:
                variation.is_winner = True
                winners_marked.add(variation.variation_id)
                winners_set += 1
        
        # #region agent log
        with open(log_path, "a", encoding="utf-8") as f:
            import json
            actual_winners = [v.variation_id for v in entry.variations if v.is_winner]
            # Check for duplicate variation IDs in the manifest
            all_variation_ids = [v.variation_id for v in entry.variations]
            duplicate_ids = [vid for vid in set(all_variation_ids) if all_variation_ids.count(vid) > 1]
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "H8", "location": f"{__file__}:432", "message": "Winners set for campaign", "data": {"campaign_id": entry.campaign_id, "winners_set": winners_set, "expected_winners": 2 if winner_ad_id and winner_landing_id else 0, "actual_winner_ids": actual_winners, "winner_ad_id": winner_ad_id, "winner_landing_id": winner_landing_id, "duplicate_variation_ids": duplicate_ids, "total_variations": len(entry.variations), "unique_variation_ids": len(set(all_variation_ids))}, "timestamp": int(time.time() * 1000)}) + "\n")
        # #endregion
        
        # Update entry winner IDs (both ad and landing)
        if winner_info:
            entry.winner_ad_variation_id = winner_ad_id
            entry.winner_landing_variation_id = winner_landing_id
            # Keep backward compatibility
            entry.winner_variation_id = winner_landing_id or winner_ad_id
    
    # Update manifest timestamp
    manifest.generated_at = datetime.now().isoformat()
    
    # Save updated manifest
    if manifest_path:
        manifest_path.write_text(
            json.dumps(manifest.model_dump(mode="json"), indent=2),
            encoding="utf-8"
        )
    
    return manifest
