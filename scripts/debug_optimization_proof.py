#!/usr/bin/env python3
"""
Debug script for optimization proof system.
Tests all components systematically and generates detailed diagnostic output.
"""
import sys
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.admin.data_loader import get_optimization_proof
from src.pipeline.generate_campaigns import _load_previous_manifest

def log_debug(message, data=None):
    """Log debug information."""
    log_entry = {
        "message": message,
        "data": data or {},
        "timestamp": __import__('time').time()
    }
    print(json.dumps(log_entry))
    return log_entry

def test_manifest_exists():
    """Test 1: Check if manifest file exists."""
    log_debug("TEST 1: Checking manifest file existence")
    
    manifest_paths = [
        "output/campaigns/campaign_manifest.json",
        "output_test/campaigns/campaign_manifest.json"
    ]
    
    for path_str in manifest_paths:
        path = Path(path_str)
        exists = path.exists()
        log_debug(f"Manifest path check: {path_str}", {"exists": exists, "absolute": str(path.absolute())})
        if exists:
            return path_str
    
    log_debug("ERROR: No manifest file found", {"checked_paths": manifest_paths})
    return None

def test_manifest_loading(manifest_path):
    """Test 2: Check if manifest can be loaded."""
    log_debug("TEST 2: Testing manifest loading", {"path": manifest_path})
    
    try:
        path = Path(manifest_path)
        manifest = _load_previous_manifest(path)
        
        if not manifest:
            log_debug("ERROR: Manifest loaded as None")
            return None
        
        log_debug("Manifest loaded successfully", {
            "version": manifest.version,
            "generated_at": manifest.generated_at,
            "total_campaigns": len(manifest.campaigns)
        })
        
        # Check campaign structure
        if manifest.campaigns:
            sample_campaign = manifest.campaigns[0]
            log_debug("Sample campaign structure", {
                "campaign_id": sample_campaign.campaign_id,
                "has_lineage": sample_campaign.lineage is not None,
                "has_keyword_history": sample_campaign.keyword_history is not None,
                "has_winner_ad": sample_campaign.winner_ad_variation_id is not None,
                "has_winner_landing": sample_campaign.winner_landing_variation_id is not None,
                "variation_count": len(sample_campaign.variations),
                "is_archived": sample_campaign.is_archived
            })
        
        return manifest
    except Exception as e:
        log_debug("ERROR: Failed to load manifest", {"error": str(e), "type": type(e).__name__})
        import traceback
        log_debug("Traceback", {"traceback": traceback.format_exc()})
        return None

def test_optimization_proof_api(manifest_path):
    """Test 3: Test the optimization proof API."""
    log_debug("TEST 3: Testing optimization proof API", {"manifest_path": manifest_path})
    
    try:
        result = get_optimization_proof(manifest_path)
        
        log_debug("Optimization proof result received", {
            "has_error": "error" in result,
            "error": result.get("error"),
            "has_lineages": "lineages" in result,
            "lineages_count": len(result.get("lineages", [])),
            "has_overall_stats": "overall_stats" in result
        })
        
        if "error" in result:
            log_debug("ERROR: API returned error", {"error": result["error"]})
            return None
        
        # Check lineages structure
        lineages = result.get("lineages", [])
        log_debug("Lineages structure", {"count": len(lineages)})
        
        for idx, lineage in enumerate(lineages[:3]):  # Check first 3
            log_debug(f"Lineage {idx} structure", {
                "root_campaign_id": lineage.get("root_campaign_id"),
                "persona_id": lineage.get("persona_id"),
                "total_rounds": lineage.get("total_rounds"),
                "has_rounds": "rounds" in lineage,
                "rounds_count": len(lineage.get("rounds", [])),
                "improvements_count": len(lineage.get("improvements", []))
            })
            
            # Check rounds
            rounds = lineage.get("rounds", [])
            for round_idx, round_data in enumerate(rounds[:2]):  # Check first 2 rounds
                log_debug(f"Lineage {idx} Round {round_idx}", {
                    "campaign_id": round_data.get("campaign_id"),
                    "optimization_round": round_data.get("optimization_round"),
                    "has_metrics": "metrics" in round_data and round_data["metrics"] is not None,
                    "has_keyword_info": "keyword_info" in round_data and round_data["keyword_info"] is not None,
                    "has_winner_margin": "winner_margin" in round_data and round_data["winner_margin"] is not None,
                    "is_archived": round_data.get("is_archived")
                })
        
        # Check overall stats
        overall_stats = result.get("overall_stats", {})
        log_debug("Overall stats", overall_stats)
        
        return result
    except Exception as e:
        log_debug("ERROR: Optimization proof API failed", {
            "error": str(e),
            "type": type(e).__name__
        })
        import traceback
        log_debug("Traceback", {"traceback": traceback.format_exc()})
        return None

def test_campaign_lineage(manifest):
    """Test 4: Test campaign lineage extraction."""
    log_debug("TEST 4: Testing campaign lineage extraction")
    
    if not manifest:
        log_debug("SKIP: No manifest available")
        return
    
    try:
        campaigns_with_lineage = 0
        campaigns_without_lineage = 0
        
        for entry in manifest.campaigns:
            lineage_path = manifest.get_campaign_lineage(entry.campaign_id)
            
            if lineage_path:
                campaigns_with_lineage += 1
                log_debug(f"Campaign {entry.campaign_id} lineage", {
                    "lineage_length": len(lineage_path),
                    "first_in_lineage": lineage_path[0].campaign_id if lineage_path else None,
                    "has_lineage_object": entry.lineage is not None,
                    "optimization_round": entry.lineage.optimization_round if entry.lineage else 0
                })
            else:
                campaigns_without_lineage += 1
                if campaigns_without_lineage <= 3:  # Log first 3
                    log_debug(f"Campaign {entry.campaign_id} has no lineage", {
                        "has_lineage_object": entry.lineage is not None
                    })
        
        log_debug("Lineage extraction summary", {
            "with_lineage": campaigns_with_lineage,
            "without_lineage": campaigns_without_lineage,
            "total": len(manifest.campaigns)
        })
    except Exception as e:
        log_debug("ERROR: Lineage extraction failed", {
            "error": str(e),
            "type": type(e).__name__
        })
        import traceback
        log_debug("Traceback", {"traceback": traceback.format_exc()})

def main():
    """Run all debug tests."""
    print("=" * 60)
    print("OPTIMIZATION PROOF DEBUG SCRIPT")
    print("=" * 60)
    print()
    
    # Test 1: Manifest exists
    manifest_path = test_manifest_exists()
    if not manifest_path:
        print("\n❌ FAILED: No manifest file found")
        return 1
    
    print(f"\n✅ Manifest found: {manifest_path}")
    
    # Test 2: Manifest loading
    manifest = test_manifest_loading(manifest_path)
    if not manifest:
        print("\n❌ FAILED: Cannot load manifest")
        return 1
    
    print(f"\n✅ Manifest loaded: {len(manifest.campaigns)} campaigns")
    
    # Test 3: Optimization proof API
    result = test_optimization_proof_api(manifest_path)
    if not result:
        print("\n❌ FAILED: Optimization proof API returned error")
        return 1
    
    if result.get("lineages"):
        print(f"\n✅ Optimization proof returned {len(result['lineages'])} lineages")
    else:
        print("\n⚠️  WARNING: No lineages found (this might be expected if no optimization campaigns exist)")
    
    # Test 4: Campaign lineage
    test_campaign_lineage(manifest)
    
    print("\n" + "=" * 60)
    print("DEBUG SCRIPT COMPLETE")
    print("=" * 60)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
