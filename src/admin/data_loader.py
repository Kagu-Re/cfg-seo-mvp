"""
Data loading utilities for admin dashboard.
"""
from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Any, Optional
import json

from src.pipeline.generate_campaigns import _load_previous_manifest
from src.pipeline.traffic_simulator import extract_winning_keywords


def load_campaign_data(manifest_path: str, include_archived: bool = False) -> Dict[str, Any]:
    """
    Load campaign data from manifest.
    
    Args:
        manifest_path: Path to manifest file (relative to workspace root)
        include_archived: If True, include archived campaigns. Default False.
    
    Returns:
        Dict with campaigns list and metadata
    """
    # Resolve path relative to workspace root
    workspace_root = Path(__file__).parent.parent.parent
    path = workspace_root / manifest_path
    
    if not path.exists():
        return {'campaigns': [], 'error': 'Manifest not found'}
    
    manifest = _load_previous_manifest(path)
    if not manifest:
        return {'campaigns': [], 'error': 'Could not load manifest'}
    
    campaigns = []
    for entry in manifest.campaigns:
        # Filter out archived campaigns unless explicitly requested
        if not include_archived and entry.is_archived:
            continue
        
        # Determine winner variation IDs (support both old and new format)
        winner_variation_ids = set()
        if entry.winner_ad_variation_id:
            winner_variation_ids.add(entry.winner_ad_variation_id)
        if entry.winner_landing_variation_id:
            winner_variation_ids.add(entry.winner_landing_variation_id)
        if entry.winner_variation_id:
            winner_variation_ids.add(entry.winner_variation_id)
        
        campaign_data = {
            'id': entry.campaign_id,
            'name': entry.campaign_name,
            'persona_id': entry.persona_id,
            'type': entry.campaign_type,
            'generated_at': entry.generation_date,
            'winner_variation_id': entry.winner_variation_id or entry.winner_ad_variation_id or entry.winner_landing_variation_id,
            'variation_count': len(entry.variations),
            'is_archived': entry.is_archived,
            'variations': []
        }
        
        for variation in entry.variations:
            # Check if this variation is a winner (using is_winner flag or checking against winner IDs)
            is_winner = variation.is_winner or (variation.variation_id in winner_variation_ids)
            
            var_data = {
                'id': variation.variation_id,
                'type': variation.variation_type,
                'headline': getattr(variation, 'headline', None),
                'cta': getattr(variation, 'cta_text', None),
                'is_winner': is_winner,
                'has_metrics': bool(variation.metrics),
                'metrics': variation.metrics if variation.metrics else None,
                'output_path': getattr(variation, 'output_path', None)
            }
            campaign_data['variations'].append(var_data)
        
        campaigns.append(campaign_data)
    
    return {
        'campaigns': campaigns,
        'generated_at': manifest.generated_at,
        'version': manifest.version
    }


def load_traffic_metrics(manifest_path: str) -> Dict[str, Any]:
    """
    Load traffic simulation metrics from manifest.
    
    Returns:
        Dict with metrics per variation
    """
    # Resolve path relative to workspace root
    workspace_root = Path(__file__).parent.parent.parent
    path = workspace_root / manifest_path
    
    if not path.exists():
        return {'metrics': []}
    
    manifest = _load_previous_manifest(path)
    if not manifest:
        return {'metrics': []}
    
    metrics = []
    for entry in manifest.campaigns:
        # Only include metrics from active (non-archived) campaigns
        if entry.is_archived:
            continue
        for variation in entry.variations:
            if variation.metrics:
                metrics.append({
                    'campaign_id': entry.campaign_id,
                    'variation_id': variation.variation_id,
                    'variation_type': variation.variation_type,
                    'is_winner': variation.is_winner,
                    'impressions': variation.metrics.get('impressions', 0),
                    'ad_clicks': variation.metrics.get('ad_clicks', 0),
                    'cta_clicks': variation.metrics.get('cta_clicks', 0),
                    'total_clicks': variation.metrics.get('total_clicks', 0),
                    'conversions': variation.metrics.get('conversions', 0),
                    'ad_ctr': variation.metrics.get('ad_ctr', 0),
                    'landing_ctr': variation.metrics.get('landing_ctr', 0),
                    'conversion_rate': variation.metrics.get('conversion_rate', 0)
                })
    
    return {'metrics': metrics}


def load_winning_keywords(manifest_path: str) -> Dict[str, List[str]]:
    """
    Load winning keywords from manifest.
    
    Returns:
        Dict mapping persona_id -> [keywords]
    """
    # Resolve path relative to workspace root
    workspace_root = Path(__file__).parent.parent.parent
    path = workspace_root / manifest_path
    
    if not path.exists():
        return {}
    
    manifest = _load_previous_manifest(path)
    if not manifest:
        return {}
    
    # Extract winners from manifest - convert to new format (ad-landing pairs)
    winners: Dict[str, Dict[str, str]] = {}
    for entry in manifest.campaigns:
        # Only include winners from active (non-archived) campaigns
        if entry.is_archived:
            continue
        # Check for new ad-landing pair format
        if entry.winner_ad_variation_id and entry.winner_landing_variation_id:
            winners[entry.campaign_id] = {
                'ad_variation_id': entry.winner_ad_variation_id,
                'landing_variation_id': entry.winner_landing_variation_id
            }
        # Fallback to legacy format
        elif entry.winner_variation_id:
            # Convert legacy string format to new dict format
            winner_id = entry.winner_variation_id
            if winner_id.startswith('landing_'):
                # Legacy: single landing page winner
                winners[entry.campaign_id] = {
                    'ad_variation_id': winner_id.replace('landing_', 'ad_'),
                    'landing_variation_id': winner_id
                }
            elif winner_id.startswith('ad_'):
                # Legacy: single ad winner
                winners[entry.campaign_id] = {
                    'ad_variation_id': winner_id,
                    'landing_variation_id': winner_id.replace('ad_', 'landing_')
                }
            else:
                # Unknown format, skip
                continue
    
    campaigns_config = "configs/campaigns.yaml"
    keywords = extract_winning_keywords(manifest, winners, campaigns_config)
    return keywords


def get_campaign_statistics(manifest_path: str) -> Dict[str, Any]:
    """
    Get campaign statistics for dashboard.
    
    Returns:
        Dict with summary statistics
    """
    data = load_campaign_data(manifest_path)
    campaigns = data.get('campaigns', [])
    
    if not campaigns:
        return {
            'total_campaigns': 0,
            'total_variations': 0,
            'winners_count': 0,
            'personas': []
        }
    
    total_variations = sum(c['variation_count'] for c in campaigns)
    winners_count = sum(1 for c in campaigns if c['winner_variation_id'])
    personas = list(set(c['persona_id'] for c in campaigns))
    
    return {
        'total_campaigns': len(campaigns),
        'total_variations': total_variations,
        'winners_count': winners_count,
        'personas': personas,
        'campaign_types': {}
    }


def get_traffic_statistics(manifest_path: str) -> Dict[str, Any]:
    """
    Get traffic simulation statistics.
    
    Returns:
        Dict with traffic summary
    """
    metrics_data = load_traffic_metrics(manifest_path)
    metrics = metrics_data.get('metrics', [])
    
    if not metrics:
        return {
            'total_impressions': 0,
            'total_clicks': 0,
            'total_conversions': 0,
            'avg_ctr': 0,
            'avg_conversion_rate': 0
        }
    
    total_impressions = sum(m['impressions'] for m in metrics)
    total_clicks = sum(m['total_clicks'] for m in metrics)
    total_conversions = sum(m['conversions'] for m in metrics)
    
    avg_ctr = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0
    avg_conversion_rate = (total_conversions / total_clicks * 100) if total_clicks > 0 else 0
    
    return {
        'total_impressions': total_impressions,
        'total_clicks': total_clicks,
        'total_conversions': total_conversions,
        'avg_ctr': avg_ctr,
        'avg_conversion_rate': avg_conversion_rate,
        'variations_with_metrics': len(metrics)
    }


def get_optimization_proof(manifest_path: str) -> Dict[str, Any]:
    """
    Analyze optimization effectiveness by comparing performance across rounds.
    
    Returns:
        Dict with optimization proof data showing improvements across rounds
    """
    # #region agent log
    import time
    import json as json_lib
    log_path = Path(__file__).parent.parent.parent / ".cursor" / "debug.log"
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "A", "location": f"{__file__}:252", "message": "get_optimization_proof entry", "data": {"manifest_path": manifest_path}, "timestamp": int(time.time() * 1000)}) + "\n")
    except: pass
    # #endregion
    
    workspace_root = Path(__file__).parent.parent.parent
    path = workspace_root / manifest_path
    
    if not path.exists():
        # #region agent log
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "F", "location": f"{__file__}:262", "message": "Manifest path does not exist", "data": {"path": str(path), "absolute": str(path.absolute())}, "timestamp": int(time.time() * 1000)}) + "\n")
        except: pass
        # #endregion
        return {'lineages': [], 'error': 'Manifest not found'}
    
    manifest = _load_previous_manifest(path)
    if not manifest:
        # #region agent log
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "F", "location": f"{__file__}:266", "message": "Failed to load manifest", "data": {"path": str(path)}, "timestamp": int(time.time() * 1000)}) + "\n")
        except: pass
        # #endregion
        return {'lineages': [], 'error': 'Could not load manifest'}
    
    # #region agent log
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "A", "location": f"{__file__}:268", "message": "Manifest loaded", "data": {"total_campaigns": len(manifest.campaigns)}, "timestamp": int(time.time() * 1000)}) + "\n")
    except: pass
    # #endregion
    
    # Group campaigns by root campaign (base campaign ID)
    root_to_lineages: Dict[str, List[Dict[str, Any]]] = {}
    
    # Get all campaigns (including archived for lineage)
    all_entries = manifest.campaigns
    
    processed_count = 0
    skipped_no_lineage = 0
    for entry in all_entries:
        # #region agent log
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "A", "location": f"{__file__}:277", "message": "Processing campaign entry", "data": {"campaign_id": entry.campaign_id, "has_lineage_object": entry.lineage is not None}, "timestamp": int(time.time() * 1000)}) + "\n")
        except: pass
        # #endregion
        
        # Get lineage path
        lineage_path = manifest.get_campaign_lineage(entry.campaign_id)
        if not lineage_path:
            # #region agent log
            skipped_no_lineage += 1
            if skipped_no_lineage <= 3:
                try:
                    with open(log_path, "a", encoding="utf-8") as f:
                        f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "A", "location": f"{__file__}:279", "message": "Skipping campaign - no lineage path", "data": {"campaign_id": entry.campaign_id}, "timestamp": int(time.time() * 1000)}) + "\n")
                except: pass
            # #endregion
            continue
        
        # Get root campaign (first in lineage)
        root_entry = lineage_path[0]
        root_id = root_entry.campaign_id
        
        # Get optimization round
        opt_round = 0
        if entry.lineage:
            opt_round = entry.lineage.optimization_round
        
        # #region agent log
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "B", "location": f"{__file__}:291", "message": "Before extracting winner metrics", "data": {"campaign_id": entry.campaign_id, "winner_ad_id": entry.winner_ad_variation_id, "winner_landing_id": entry.winner_landing_variation_id, "variations_count": len(entry.variations)}, "timestamp": int(time.time() * 1000)}) + "\n")
        except: pass
        # #endregion
        
        # Extract winner metrics (combining ad + landing if available)
        winner_metrics = _extract_winner_metrics(entry)
        
        # #region agent log
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "B", "location": f"{__file__}:292", "message": "After extracting winner metrics", "data": {"campaign_id": entry.campaign_id, "has_metrics": winner_metrics is not None}, "timestamp": int(time.time() * 1000)}) + "\n")
        except: pass
        # #endregion
        
        # Get keyword history
        keyword_info = None
        if entry.keyword_history:
            keyword_info = {
                'original': entry.keyword_history.original_keyword,
                'winning': entry.keyword_history.winning_keyword,
                'added': entry.keyword_history.added_keywords,
                'all': entry.keyword_history.get_all_keywords()
            }
        
        # #region agent log
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "C", "location": f"{__file__}:304", "message": "Before calculating winner margin", "data": {"campaign_id": entry.campaign_id}, "timestamp": int(time.time() * 1000)}) + "\n")
        except: pass
        # #endregion
        
        # Calculate winner margin (how much better than alternatives)
        winner_margin = _calculate_winner_margin(entry)
        
        # #region agent log
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "C", "location": f"{__file__}:305", "message": "After calculating winner margin", "data": {"campaign_id": entry.campaign_id, "has_margin": winner_margin is not None}, "timestamp": int(time.time() * 1000)}) + "\n")
        except: pass
        # #endregion
        
        round_data = {
            'campaign_id': entry.campaign_id,
            'campaign_name': entry.campaign_name,
            'persona_id': entry.persona_id,
            'optimization_round': opt_round,
            'generated_at': entry.generation_date,
            'is_archived': entry.is_archived,
            'metrics': winner_metrics,
            'keyword_info': keyword_info,
            'winner_margin': winner_margin
        }
        
        if root_id not in root_to_lineages:
            root_to_lineages[root_id] = []
        root_to_lineages[root_id].append(round_data)
        processed_count += 1
    
    # #region agent log
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "A", "location": f"{__file__}:322", "message": "Finished processing campaigns", "data": {"processed": processed_count, "skipped_no_lineage": skipped_no_lineage, "total": len(all_entries), "root_to_lineages_count": len(root_to_lineages)}, "timestamp": int(time.time() * 1000)}) + "\n")
    except: pass
    # #endregion
    
    # Sort rounds within each lineage and calculate improvements
    lineages = []
    for root_id, rounds in root_to_lineages.items():
        # #region agent log
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "D", "location": f"{__file__}:330", "message": "Processing lineage", "data": {"root_id": root_id, "rounds_count": len(rounds)}, "timestamp": int(time.time() * 1000)}) + "\n")
        except: pass
        # #endregion
        
        # Sort by optimization round
        rounds_sorted = sorted(rounds, key=lambda x: x['optimization_round'])
        
        # Calculate improvements between consecutive rounds
        improvements = []
        for i in range(1, len(rounds_sorted)):
            prev = rounds_sorted[i-1]
            curr = rounds_sorted[i]
            # #region agent log
            try:
                with open(log_path, "a", encoding="utf-8") as f:
                    f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "D", "location": f"{__file__}:338", "message": "Calculating improvement", "data": {"root_id": root_id, "prev_round": prev['optimization_round'], "curr_round": curr['optimization_round'], "prev_has_metrics": prev['metrics'] is not None, "curr_has_metrics": curr['metrics'] is not None}, "timestamp": int(time.time() * 1000)}) + "\n")
            except: pass
            # #endregion
            improvement = _calculate_improvement(prev['metrics'], curr['metrics'])
            improvements.append(improvement)
        
        # Get base campaign info
        base_round = rounds_sorted[0] if rounds_sorted else None
        persona_id = base_round['persona_id'] if base_round else None
        
        lineages.append({
            'root_campaign_id': root_id,
            'persona_id': persona_id,
            'base_campaign_name': base_round['campaign_name'] if base_round else 'Unknown',
            'rounds': rounds_sorted,
            'improvements': improvements,
            'total_rounds': len(rounds_sorted),
            'latest_round': rounds_sorted[-1] if rounds_sorted else None
        })
    
    # Calculate overall statistics
    overall_stats = _calculate_overall_stats(lineages)
    
    # #region agent log
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "A", "location": f"{__file__}:356", "message": "Returning optimization proof result", "data": {"lineages_count": len(lineages), "has_overall_stats": overall_stats is not None}, "timestamp": int(time.time() * 1000)}) + "\n")
    except: pass
    # #endregion
    
    return {
        'lineages': lineages,
        'overall_stats': overall_stats
    }


def _extract_winner_metrics(entry) -> Optional[Dict[str, float]]:
    """Extract combined metrics from winning ad-landing pair."""
    # #region agent log
    import time
    import json as json_lib
    log_path = Path(__file__).parent.parent.parent / ".cursor" / "debug.log"
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "B", "location": f"{__file__}:365", "message": "_extract_winner_metrics entry", "data": {"campaign_id": entry.campaign_id, "has_winner_ad": entry.winner_ad_variation_id is not None, "has_winner_landing": entry.winner_landing_variation_id is not None, "has_winner_legacy": entry.winner_variation_id is not None}, "timestamp": int(time.time() * 1000)}) + "\n")
    except: pass
    # #endregion
    
    if not entry.winner_ad_variation_id or not entry.winner_landing_variation_id:
        # Fallback to legacy single winner
        if entry.winner_variation_id:
            winner_var = next((v for v in entry.variations if v.variation_id == entry.winner_variation_id), None)
            if winner_var and winner_var.metrics:
                return winner_var.metrics.copy()
        return None
    
    # Get ad and landing metrics
    ad_var = next((v for v in entry.variations if v.variation_id == entry.winner_ad_variation_id), None)
    landing_var = next((v for v in entry.variations if v.variation_id == entry.winner_landing_variation_id), None)
    
    # #region agent log
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "B", "location": f"{__file__}:378", "message": "Winner variation lookup", "data": {"campaign_id": entry.campaign_id, "ad_var_found": ad_var is not None, "landing_var_found": landing_var is not None, "winner_ad_id": entry.winner_ad_variation_id, "winner_landing_id": entry.winner_landing_variation_id, "all_variation_ids": [v.variation_id for v in entry.variations]}, "timestamp": int(time.time() * 1000)}) + "\n")
    except: pass
    # #endregion
    
    if not ad_var or not landing_var:
        # #region agent log
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json_lib.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": "B", "location": f"{__file__}:383", "message": "ERROR: Winner variations not found", "data": {"campaign_id": entry.campaign_id}, "timestamp": int(time.time() * 1000)}) + "\n")
        except: pass
        # #endregion
        return None
    
    ad_metrics = ad_var.metrics or {}
    landing_metrics = landing_var.metrics or {}
    
    # Combine metrics
    ad_impressions = ad_metrics.get('impressions', 0)
    ad_clicks = ad_metrics.get('ad_clicks', 0)
    landing_impressions = landing_metrics.get('impressions', 0)  # Includes traffic from ad clicks
    cta_clicks = landing_metrics.get('cta_clicks', 0)
    conversions = landing_metrics.get('conversions', 0)
    
    ad_ctr = ad_metrics.get('ad_ctr', 0)
    landing_ctr = landing_metrics.get('landing_ctr', 0)
    conversion_rate = landing_metrics.get('conversion_rate', 0)
    
    # Full funnel metrics
    total_funnel_clicks = ad_clicks + cta_clicks
    full_funnel_conversion_rate = (conversions / ad_impressions) if ad_impressions > 0 else 0
    
    return {
        'impressions': float(ad_impressions),
        'ad_clicks': float(ad_clicks),
        'cta_clicks': float(cta_clicks),
        'total_clicks': float(total_funnel_clicks),
        'conversions': float(conversions),
        'ad_ctr': float(ad_ctr),
        'landing_ctr': float(landing_ctr),
        'conversion_rate': float(conversion_rate),
        'full_funnel_conversion_rate': float(full_funnel_conversion_rate)
    }


def _calculate_winner_margin(entry) -> Optional[Dict[str, Any]]:
    """Calculate how much better the winner is compared to alternatives."""
    if not entry.winner_ad_variation_id or not entry.winner_landing_variation_id:
        return None
    
    # Get winner metrics
    winner_metrics = _extract_winner_metrics(entry)
    if not winner_metrics:
        return None
    
    # Get all ad-landing pairs and their metrics
    ads = [v for v in entry.variations if v.variation_id.startswith('ad_')]
    landings = [v for v in entry.variations if v.variation_id.startswith('landing_')]
    
    pair_scores = []
    for ad_var in ads:
        for landing_var in landings:
            # Simple pairing check (matching var_idx)
            ad_parts = ad_var.variation_id.split('_')
            landing_parts = landing_var.variation_id.split('_')
            if len(ad_parts) >= 2 and len(landing_parts) >= 2:
                if ad_parts[1] == landing_parts[1]:  # Same var_idx
                    ad_m = ad_var.metrics or {}
                    landing_m = landing_var.metrics or {}
                    total_clicks = ad_m.get('ad_clicks', 0) + landing_m.get('cta_clicks', 0)
                    pair_scores.append(total_clicks)
    
    if not pair_scores:
        return None
    
    winner_total_clicks = winner_metrics.get('total_clicks', 0)
    if winner_total_clicks == 0:
        return None
    
    # Calculate margin
    pair_scores_sorted = sorted(pair_scores, reverse=True)
    if len(pair_scores_sorted) < 2:
        return None
    
    second_best = pair_scores_sorted[1] if pair_scores_sorted[0] == winner_total_clicks else pair_scores_sorted[0]
    
    if second_best == 0:
        margin_pct = 100.0
    else:
        margin_pct = ((winner_total_clicks - second_best) / second_best) * 100
    
    avg_others = sum(s for s in pair_scores if s != winner_total_clicks) / max(1, len(pair_scores) - 1)
    
    return {
        'winner_total_clicks': float(winner_total_clicks),
        'second_best_clicks': float(second_best),
        'margin_percentage': float(margin_pct),
        'average_others': float(avg_others),
        'total_pairs': len(pair_scores)
    }


def _calculate_improvement(prev_metrics: Optional[Dict[str, float]], curr_metrics: Optional[Dict[str, float]]) -> Dict[str, Any]:
    """Calculate improvement from previous round to current round."""
    if not prev_metrics or not curr_metrics:
        return {
            'has_comparison': False,
            'improvement_pct': 0.0,
            'improvements': {}
        }
    
    improvements = {}
    
    # Calculate improvements for key metrics
    metrics_to_compare = ['total_clicks', 'conversions', 'ad_ctr', 'conversion_rate', 'full_funnel_conversion_rate']
    
    for metric in metrics_to_compare:
        prev_val = prev_metrics.get(metric, 0)
        curr_val = curr_metrics.get(metric, 0)
        
        if prev_val == 0:
            improvement_pct = 100.0 if curr_val > 0 else 0.0
        else:
            improvement_pct = ((curr_val - prev_val) / prev_val) * 100
        
        improvements[metric] = {
            'previous': float(prev_val),
            'current': float(curr_val),
            'improvement_pct': float(improvement_pct),
            'is_positive': improvement_pct > 0
        }
    
    # Overall improvement score (weighted average)
    weights = {
        'total_clicks': 0.2,
        'conversions': 0.3,
        'full_funnel_conversion_rate': 0.3,
        'ad_ctr': 0.1,
        'conversion_rate': 0.1
    }
    
    overall_improvement = sum(
        improvements[m]['improvement_pct'] * weights.get(m, 0)
        for m in metrics_to_compare
    )
    
    return {
        'has_comparison': True,
        'improvement_pct': float(overall_improvement),
        'improvements': improvements,
        'is_improving': overall_improvement > 0
    }


def _calculate_overall_stats(lineages: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate overall optimization statistics."""
    if not lineages:
        return {
            'total_lineages': 0,
            'average_improvements': {},
            'improving_campaigns': 0,
            'total_optimization_rounds': 0
        }
    
    all_improvements = []
    improving_count = 0
    
    for lineage in lineages:
        if lineage['improvements']:
            for improvement in lineage['improvements']:
                if improvement['has_comparison']:
                    all_improvements.append(improvement['improvement_pct'])
                    if improvement['is_improving']:
                        improving_count += 1
    
    avg_improvement = sum(all_improvements) / len(all_improvements) if all_improvements else 0.0
    
    total_rounds = sum(l['total_rounds'] for l in lineages)
    
    return {
        'total_lineages': len(lineages),
        'average_improvement_pct': float(avg_improvement),
        'improving_transitions': improving_count,
        'total_transitions': len(all_improvements),
        'improvement_rate': (improving_count / len(all_improvements) * 100) if all_improvements else 0.0,
        'total_optimization_rounds': total_rounds
    }
