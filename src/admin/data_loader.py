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
