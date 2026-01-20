"""
Compare rhythm metrics before and after rhythm-aware generation.

This script:
1. Analyzes rhythm metrics in generated content
2. Compares description blocks (should have improved)
3. Reports improvement statistics
"""
import json
import re
from pathlib import Path
from typing import Dict, Any, List
from collections import defaultdict

from src.harness.core import Harness
from src.harness.types import DraftBlock
from src.synth.rhythm_aware import calculate_sentence_length_variance, get_punctuation_diversity


def analyze_rhythm_metrics(text: str) -> Dict[str, float]:
    """Analyze rhythm metrics for a text block."""
    sentences = [s.strip() for s in re.split(r'[.!?;]+', text) if s.strip()]
    
    if len(sentences) < 2:
        return {
            "variance": 0.0,
            "diversity": get_punctuation_diversity(text),
            "sentence_count": len(sentences)
        }
    
    return {
        "variance": calculate_sentence_length_variance(sentences),
        "diversity": get_punctuation_diversity(text),
        "sentence_count": len(sentences)
    }


def analyze_description_blocks(manifest_path: Path) -> Dict[str, Any]:
    """Analyze rhythm metrics in description blocks from manifest."""
    if not manifest_path.exists():
        return {"error": "Manifest not found"}
    
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    
    shops = manifest.get("shops", [])
    metrics = {
        "total_shops": len(shops),
        "description_blocks": [],
        "summary": {
            "total_blocks": 0,
            "multi_sentence_blocks": 0,
            "avg_variance": 0.0,
            "avg_diversity": 0.0,
            "blocks_meeting_variance_threshold": 0,
            "blocks_meeting_diversity_threshold": 0
        }
    }
    
    all_variances = []
    all_diversities = []
    
    for shop in shops:
        descriptions = shop.get("descriptions", {})
        
        for desc_type in ["front", "interior", "kitchen", "ingredients"]:
            desc_blocks = descriptions.get(desc_type, [])
            
            for i, desc_block in enumerate(desc_blocks):
                if isinstance(desc_block, dict):
                    text = desc_block.get("text", "")
                elif isinstance(desc_block, str):
                    text = desc_block
                else:
                    continue
                
                if not text:
                    continue
                
                block_metrics = analyze_rhythm_metrics(text)
                block_metrics["shop_id"] = shop.get("place_id", "unknown")
                block_metrics["type"] = desc_type
                block_metrics["index"] = i
                
                metrics["description_blocks"].append(block_metrics)
                metrics["summary"]["total_blocks"] += 1
                
                if block_metrics["sentence_count"] >= 2:
                    metrics["summary"]["multi_sentence_blocks"] += 1
                    all_variances.append(block_metrics["variance"])
                    all_diversities.append(block_metrics["diversity"])
                    
                    if block_metrics["variance"] >= 0.3:
                        metrics["summary"]["blocks_meeting_variance_threshold"] += 1
                    if block_metrics["diversity"] >= 0.5:
                        metrics["summary"]["blocks_meeting_diversity_threshold"] += 1
    
    if all_variances:
        metrics["summary"]["avg_variance"] = sum(all_variances) / len(all_variances)
    if all_diversities:
        metrics["summary"]["avg_diversity"] = sum(all_diversities) / len(all_diversities)
    
    return metrics


def analyze_menu_item_descriptions_from_html(output_dir: Path) -> Dict[str, Any]:
    """Analyze rhythm metrics in menu item descriptions from HTML files."""
    if not output_dir.exists():
        return {"error": "Output directory not found"}
    
    metrics = {
        "total_files": 0,
        "menu_items": [],
        "summary": {
            "total_items": 0,
            "multi_sentence_items": 0,
            "avg_variance": 0.0,
            "avg_diversity": 0.0,
            "items_meeting_variance_threshold": 0,
            "items_meeting_diversity_threshold": 0
        }
    }
    
    all_variances = []
    all_diversities = []
    
    # Find all HTML files in ads directory
    html_files = list((output_dir / "campaigns").rglob("ads/*.html"))
    
    for html_file in html_files:
        try:
            with open(html_file, "r", encoding="utf-8") as f:
                content = f.read()
            
            # Extract menu item descriptions from ad-item-description divs
            # Pattern: <div class="ad-item-description"...><p>...description...</p></div>
            desc_matches = re.findall(
                r'<div[^>]*class="ad-item-description"[^>]*>.*?<p[^>]*>(.*?)</p>',
                content,
                re.DOTALL | re.IGNORECASE
            )
            
            for desc_html in desc_matches:
                # Remove HTML tags
                description = re.sub(r'<[^>]+>', '', desc_html).strip()
                if not description:
                    continue
                
                item_metrics = analyze_rhythm_metrics(description)
                item_metrics["file"] = html_file.name
                
                metrics["menu_items"].append(item_metrics)
                metrics["summary"]["total_items"] += 1
                metrics["total_files"] += 1
                
                if item_metrics["sentence_count"] >= 2:
                    metrics["summary"]["multi_sentence_items"] += 1
                    all_variances.append(item_metrics["variance"])
                    all_diversities.append(item_metrics["diversity"])
                    
                    if item_metrics["variance"] >= 0.3:
                        metrics["summary"]["items_meeting_variance_threshold"] += 1
                    if item_metrics["diversity"] >= 0.5:
                        metrics["summary"]["items_meeting_diversity_threshold"] += 1
        except Exception as e:
            continue
    
    if all_variances:
        metrics["summary"]["avg_variance"] = sum(all_variances) / len(all_variances)
    if all_diversities:
        metrics["summary"]["avg_diversity"] = sum(all_diversities) / len(all_diversities)
    
    return metrics


def main():
    """Main comparison function."""
    print("=" * 70)
    print("RHYTHM IMPROVEMENT COMPARISON")
    print("=" * 70)
    print()
    
    # Analyze new generation (with rhythm-aware)
    manifest_path = Path("output_test_rhythm/campaigns/campaign_manifest.json")
    
    if not manifest_path.exists():
        print(f"[ERROR] Manifest not found: {manifest_path}")
        print("Please generate campaigns first:")
        print("  python -m src.pipeline.generate_campaigns --out output_test_rhythm")
        return
    
    print("[ANALYZING] New generation (with rhythm-aware)...")
    print("-" * 70)
    
    output_dir = Path("output_test_rhythm")
    desc_metrics = analyze_description_blocks(manifest_path)
    menu_metrics = analyze_menu_item_descriptions_from_html(output_dir)
    
    if "error" in desc_metrics:
        print(f"[ERROR] {desc_metrics['error']}")
        return
    
    print("\n[DESCRIPTION BLOCKS]")
    print(f"  Total shops: {desc_metrics['total_shops']}")
    print(f"  Total description blocks: {desc_metrics['summary']['total_blocks']}")
    print(f"  Multi-sentence blocks: {desc_metrics['summary']['multi_sentence_blocks']}")
    
    if desc_metrics['summary']['multi_sentence_blocks'] > 0:
        print(f"  Average sentence length variance: {desc_metrics['summary']['avg_variance']:.3f}")
        print(f"  Average punctuation diversity: {desc_metrics['summary']['avg_diversity']:.3f}")
        print(f"  Blocks meeting variance threshold (>=0.3): {desc_metrics['summary']['blocks_meeting_variance_threshold']}/{desc_metrics['summary']['multi_sentence_blocks']}")
        print(f"  Blocks meeting diversity threshold (>=0.5): {desc_metrics['summary']['blocks_meeting_diversity_threshold']}/{desc_metrics['summary']['multi_sentence_blocks']}")
    
    print("\n[MENU ITEM DESCRIPTIONS]")
    print(f"  Total menu items: {menu_metrics['summary']['total_items']}")
    print(f"  Multi-sentence items: {menu_metrics['summary']['multi_sentence_items']}")
    
    if menu_metrics['summary']['multi_sentence_items'] > 0:
        print(f"  Average sentence length variance: {menu_metrics['summary']['avg_variance']:.3f}")
        print(f"  Average punctuation diversity: {menu_metrics['summary']['avg_diversity']:.3f}")
        print(f"  Items meeting variance threshold (>=0.3): {menu_metrics['summary']['items_meeting_variance_threshold']}/{menu_metrics['summary']['multi_sentence_items']}")
        print(f"  Items meeting diversity threshold (>=0.5): {menu_metrics['summary']['items_meeting_diversity_threshold']}/{menu_metrics['summary']['multi_sentence_items']}")
    
    # Summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    
    desc_improvement = ""
    if desc_metrics['summary']['multi_sentence_blocks'] > 0:
        variance_pct = (desc_metrics['summary']['blocks_meeting_variance_threshold'] / desc_metrics['summary']['multi_sentence_blocks']) * 100
        diversity_pct = (desc_metrics['summary']['blocks_meeting_diversity_threshold'] / desc_metrics['summary']['multi_sentence_blocks']) * 100
        desc_improvement = f"  Description blocks: {variance_pct:.1f}% meet variance, {diversity_pct:.1f}% meet diversity"
    
    menu_improvement = ""
    if menu_metrics['summary']['multi_sentence_items'] > 0:
        variance_pct = (menu_metrics['summary']['items_meeting_variance_threshold'] / menu_metrics['summary']['multi_sentence_items']) * 100
        diversity_pct = (menu_metrics['summary']['items_meeting_diversity_threshold'] / menu_metrics['summary']['multi_sentence_items']) * 100
        menu_improvement = f"  Menu items: {variance_pct:.1f}% meet variance, {diversity_pct:.1f}% meet diversity"
    
    if desc_improvement:
        print(desc_improvement)
    if menu_improvement:
        print(menu_improvement)
    
    print(f"\n{'='*70}")
    print("[OK] Analysis complete!")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
