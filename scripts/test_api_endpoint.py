#!/usr/bin/env python3
"""
Test the optimization proof API endpoint directly.
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.admin.data_loader import get_optimization_proof

def main():
    manifest_path = "output/campaigns/campaign_manifest.json"
    
    print("Testing optimization proof API...")
    print(f"Manifest: {manifest_path}")
    print()
    
    result = get_optimization_proof(manifest_path)
    
    # Check for errors
    if "error" in result:
        print(f"ERROR: {result['error']}")
        return 1
    
    # Print summary
    print("SUCCESS!")
    print(f"Lineages: {len(result.get('lineages', []))}")
    print(f"Overall stats: {result.get('overall_stats', {})}")
    print()
    
    # Print first lineage as sample
    lineages = result.get('lineages', [])
    if lineages:
        lineage = lineages[0]
        print(f"Sample lineage: {lineage['root_campaign_id']}")
        print(f"  Rounds: {lineage['total_rounds']}")
        print(f"  Improvements: {len(lineage['improvements'])}")
        print()
        
        # Check if JSON serializable
        try:
            json_str = json.dumps(result, indent=2, default=str)
            print("JSON serialization: OK")
            print(f"Response size: {len(json_str)} bytes")
        except Exception as e:
            print(f"JSON serialization ERROR: {e}")
            return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
