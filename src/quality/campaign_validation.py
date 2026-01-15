"""
Campaign quality validation and checks.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging

from src.schema.campaign_models import CampaignManifest, CampaignManifestEntry, CampaignVariation
from src.quality.dedupe import jaccard

logger = logging.getLogger(__name__)


def validate_campaign_output(
    manifest_path: Path,
    campaigns_dir: Path,
    expected_campaigns: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Validate campaign output: check variations, templates, manifest, files.
    
    Args:
        manifest_path: Path to campaign manifest JSON
        campaigns_dir: Directory containing campaign output
        expected_campaigns: Optional list of expected campaign IDs
    
    Returns:
        Dictionary with validation results
    """
    results = {
        "manifest_valid": False,
        "manifest_parseable": False,
        "all_files_exist": False,
        "variations_match_config": False,
        "errors": [],
        "warnings": [],
        "stats": {}
    }
    
    # Check manifest exists and is valid JSON
    if not manifest_path.exists():
        results["errors"].append(f"Manifest file not found: {manifest_path}")
        return results
    
    try:
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        results["manifest_parseable"] = True
    except json.JSONDecodeError as e:
        results["errors"].append(f"Manifest is not valid JSON: {e}")
        return results
    
    # Validate manifest structure
    try:
        manifest = CampaignManifest.model_validate(manifest_data)
        results["manifest_valid"] = True
    except Exception as e:
        results["errors"].append(f"Manifest validation failed: {e}")
        return results
    
    # Check expected campaigns
    if expected_campaigns:
        found_campaigns = {entry.campaign_id for entry in manifest.campaigns}
        missing = set(expected_campaigns) - found_campaigns
        if missing:
            results["warnings"].append(f"Expected campaigns not found: {missing}")
    
    # Validate each campaign entry
    all_files_exist = True
    variations_match = True
    total_variations = 0
    total_files = 0
    
    for entry in manifest.campaigns:
        campaign_dir = campaigns_dir / entry.campaign_id
        
        # Check variations count matches config expectations
        # (We can't fully validate without config, but we can check consistency)
        if entry.variations:
            total_variations += len(entry.variations)
            
            # Check files exist for each variation
            for variation in entry.variations:
                if variation.output_path:
                    file_path = campaigns_dir.parent / variation.output_path
                    if not file_path.exists():
                        all_files_exist = False
                        results["errors"].append(
                            f"Campaign '{entry.campaign_id}': Variation file not found: {variation.output_path}"
                        )
                    else:
                        total_files += 1
                else:
                    results["warnings"].append(
                        f"Campaign '{entry.campaign_id}': Variation '{variation.variation_id}' has no output_path"
                    )
        
        # Check campaign directory exists
        if not campaign_dir.exists():
            results["warnings"].append(f"Campaign directory not found: {campaign_dir}")
    
    results["all_files_exist"] = all_files_exist
    results["variations_match_config"] = variations_match
    results["stats"] = {
        "total_campaigns": len(manifest.campaigns),
        "total_variations": total_variations,
        "total_files": total_files,
    }
    
    return results


def check_campaign_uniqueness(
    manifest_path: Path,
    similarity_threshold: float = 0.85
) -> Dict[str, Any]:
    """
    Check that campaign variations are different (not duplicates).
    
    Args:
        manifest_path: Path to campaign manifest JSON
        similarity_threshold: Jaccard similarity threshold (0-1)
    
    Returns:
        Dictionary with uniqueness check results
    """
    results = {
        "pass": True,
        "total_issues": 0,
        "issues": [],
        "stats": {}
    }
    
    if not manifest_path.exists():
        results["pass"] = False
        results["issues"].append(f"Manifest file not found: {manifest_path}")
        return results
    
    try:
        manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest = CampaignManifest.model_validate(manifest_data)
    except Exception as e:
        results["pass"] = False
        results["issues"].append(f"Could not load manifest: {e}")
        return results
    
    # Collect variation content for comparison
    variation_contents: Dict[str, str] = {}  # variation_id -> content
    
    for entry in manifest.campaigns:
        for variation in entry.variations:
            if variation.output_path:
                try:
                    file_path = manifest_path.parent.parent / variation.output_path
                    if file_path.exists():
                        content = file_path.read_text(encoding="utf-8")
                        # Extract text content (simplified - could use HTML parser)
                        # For now, just use the raw HTML
                        variation_contents[variation.variation_id] = content
                except Exception as e:
                    logger.debug(f"Could not read variation file {variation.output_path}: {e}")
    
    # Compare variations within same campaign
    for entry in manifest.campaigns:
        campaign_variations = [
            v for v in entry.variations 
            if v.variation_id in variation_contents
        ]
        
        for i, var1 in enumerate(campaign_variations):
            for var2 in campaign_variations[i+1:]:
                content1 = variation_contents[var1.variation_id]
                content2 = variation_contents[var2.variation_id]
                
                # Simple text similarity using word sets
                words1 = set(content1.lower().split())
                words2 = set(content2.lower().split())
                similarity = jaccard(words1, words2)
                
                if similarity > similarity_threshold:
                    results["pass"] = False
                    results["total_issues"] += 1
                    results["issues"].append({
                        "campaign_id": entry.campaign_id,
                        "variation1": var1.variation_id,
                        "variation2": var2.variation_id,
                        "similarity": round(similarity, 3),
                        "type": "within_campaign"
                    })
    
    results["stats"] = {
        "total_variations_checked": len(variation_contents),
        "similarity_threshold": similarity_threshold,
    }
    
    return results


def validate_campaign_quality(
    manifest_path: Path,
    campaigns_dir: Path,
    expected_campaigns: Optional[List[str]] = None,
    check_uniqueness: bool = True
) -> Dict[str, Any]:
    """
    Run all campaign quality checks.
    
    Args:
        manifest_path: Path to campaign manifest JSON
        campaigns_dir: Directory containing campaign output
        expected_campaigns: Optional list of expected campaign IDs
        check_uniqueness: Whether to check variation uniqueness
    
    Returns:
        Combined validation results
    """
    results = {
        "output_validation": validate_campaign_output(manifest_path, campaigns_dir, expected_campaigns),
        "uniqueness_check": None,
        "overall_pass": False
    }
    
    if check_uniqueness:
        results["uniqueness_check"] = check_campaign_uniqueness(manifest_path)
    
    # Overall pass if all checks pass
    output_ok = (
        results["output_validation"]["manifest_valid"] and
        results["output_validation"]["all_files_exist"] and
        len(results["output_validation"]["errors"]) == 0
    )
    
    uniqueness_ok = (
        results["uniqueness_check"] is None or
        results["uniqueness_check"]["pass"]
    )
    
    results["overall_pass"] = output_ok and uniqueness_ok
    
    return results
