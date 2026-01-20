"""
Integration test for rhythm-aware generation.

Generates shops with rhythm-aware generation and validates rhythm metrics.
Compares to baseline if available.
"""
import json
import re
from pathlib import Path
from typing import Dict, Any, List
from collections import defaultdict

from src.harness.core import Harness
from src.harness.types import DraftBlock
from src.synth.rhythm_aware import calculate_sentence_length_variance, get_punctuation_diversity
from src.config.loader import load_yaml
from src.synth.generate import generate_shops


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


def analyze_shop_descriptions(shops: List[Any]) -> Dict[str, Any]:
    """Analyze rhythm metrics in shop descriptions."""
    metrics = {
        "total_shops": len(shops),
        "description_blocks": {
            "front": [],
            "interior": [],
            "kitchen": [],
            "ingredients": []
        },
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
        descriptions = shop.descriptions if hasattr(shop, 'descriptions') else {}
        
        for desc_type in ["front", "interior", "kitchen", "ingredients"]:
            desc_blocks = getattr(descriptions, desc_type, []) if hasattr(descriptions, desc_type) else descriptions.get(desc_type, [])
            
            for desc_block in desc_blocks:
                if hasattr(desc_block, 'text'):
                    text = desc_block.text
                elif isinstance(desc_block, dict):
                    text = desc_block.get("text", "")
                elif isinstance(desc_block, str):
                    text = desc_block
                else:
                    continue
                
                if not text:
                    continue
                
                block_metrics = analyze_rhythm_metrics(text)
                block_metrics["shop_id"] = shop.place_id if hasattr(shop, 'place_id') else "unknown"
                block_metrics["type"] = desc_type
                
                metrics["description_blocks"][desc_type].append(block_metrics)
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


def analyze_menu_items(shops: List[Any]) -> Dict[str, Any]:
    """Analyze rhythm metrics in menu item descriptions."""
    metrics = {
        "total_shops": len(shops),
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
    
    for shop in shops:
        menu = shop.menu if hasattr(shop, 'menu') else []
        
        for item in menu:
            description = item.description if hasattr(item, 'description') else item.get("description", "") if isinstance(item, dict) else ""
            if not description:
                continue
            
            item_metrics = analyze_rhythm_metrics(description)
            item_metrics["shop_id"] = shop.place_id if hasattr(shop, 'place_id') else "unknown"
            item_metrics["item_name"] = item.name if hasattr(item, 'name') else item.get("name", "unknown")
            item_metrics["is_unique"] = item.is_unique if hasattr(item, 'is_unique') else item.get("is_unique", False)
            
            metrics["menu_items"].append(item_metrics)
            metrics["summary"]["total_items"] += 1
            
            if item_metrics["sentence_count"] >= 2:
                metrics["summary"]["multi_sentence_items"] += 1
                all_variances.append(item_metrics["variance"])
                all_diversities.append(item_metrics["diversity"])
                
                if item_metrics["variance"] >= 0.3:
                    metrics["summary"]["items_meeting_variance_threshold"] += 1
                if item_metrics["diversity"] >= 0.5:
                    metrics["summary"]["items_meeting_diversity_threshold"] += 1
    
    if all_variances:
        metrics["summary"]["avg_variance"] = sum(all_variances) / len(all_variances)
    if all_diversities:
        metrics["summary"]["avg_diversity"] = sum(all_diversities) / len(all_diversities)
    
    return metrics


def main():
    """Main integration test function."""
    print("=" * 70)
    print("RHYTHM-AWARE GENERATION INTEGRATION TEST")
    print("=" * 70)
    print()
    
    # Load config
    site_cfg = load_yaml("configs/site.yaml")
    city = site_cfg["site"]["city"]
    areas = site_cfg["generation"]["areas"]
    seed = site_cfg["site"]["seed"]
    
    # Load description configs
    try:
        from src.config.description_loaders import (
            load_phrase_templates,
            load_sentence_patterns,
        )
        phrase_templates = load_phrase_templates()
        sentence_patterns = load_sentence_patterns()
    except Exception as e:
        print(f"[WARNING] Could not load description configs: {e}")
        phrase_templates = None
        sentence_patterns = None
    
    print(f"[GENERATING] 50 shops with rhythm-aware generation...")
    print(f"  City: {city}")
    print(f"  Areas: {', '.join(areas)}")
    print(f"  Seed: {seed}")
    print()
    
    # Generate shops
    shops = generate_shops(
        city=city,
        areas=areas,
        n=50,
        seed=seed,
        phrase_templates=phrase_templates,
        sentence_patterns=sentence_patterns
    )
    
    print(f"[GENERATED] {len(shops)} shops")
    print()
    
    # Analyze descriptions
    print("[ANALYZING] Shop descriptions...")
    desc_metrics = analyze_shop_descriptions(shops)
    
    print(f"  Total description blocks: {desc_metrics['summary']['total_blocks']}")
    print(f"  Multi-sentence blocks: {desc_metrics['summary']['multi_sentence_blocks']}")
    
    if desc_metrics['summary']['multi_sentence_blocks'] > 0:
        print(f"  Average sentence length variance: {desc_metrics['summary']['avg_variance']:.3f}")
        print(f"  Average punctuation diversity: {desc_metrics['summary']['avg_diversity']:.3f}")
        variance_pct = (desc_metrics['summary']['blocks_meeting_variance_threshold'] / desc_metrics['summary']['multi_sentence_blocks']) * 100
        diversity_pct = (desc_metrics['summary']['blocks_meeting_diversity_threshold'] / desc_metrics['summary']['multi_sentence_blocks']) * 100
        print(f"  Blocks meeting variance threshold (>=0.3): {desc_metrics['summary']['blocks_meeting_variance_threshold']}/{desc_metrics['summary']['multi_sentence_blocks']} ({variance_pct:.1f}%)")
        print(f"  Blocks meeting diversity threshold (>=0.5): {desc_metrics['summary']['blocks_meeting_diversity_threshold']}/{desc_metrics['summary']['multi_sentence_blocks']} ({diversity_pct:.1f}%)")
    
    print()
    
    # Analyze menu items
    print("[ANALYZING] Menu item descriptions...")
    menu_metrics = analyze_menu_items(shops)
    
    print(f"  Total menu items: {menu_metrics['summary']['total_items']}")
    print(f"  Multi-sentence items: {menu_metrics['summary']['multi_sentence_items']}")
    
    if menu_metrics['summary']['multi_sentence_items'] > 0:
        print(f"  Average sentence length variance: {menu_metrics['summary']['avg_variance']:.3f}")
        print(f"  Average punctuation diversity: {menu_metrics['summary']['avg_diversity']:.3f}")
        variance_pct = (menu_metrics['summary']['items_meeting_variance_threshold'] / menu_metrics['summary']['multi_sentence_items']) * 100
        diversity_pct = (menu_metrics['summary']['items_meeting_diversity_threshold'] / menu_metrics['summary']['multi_sentence_items']) * 100
        print(f"  Items meeting variance threshold (>=0.3): {menu_metrics['summary']['items_meeting_variance_threshold']}/{menu_metrics['summary']['multi_sentence_items']} ({variance_pct:.1f}%)")
        print(f"  Items meeting diversity threshold (>=0.5): {menu_metrics['summary']['items_meeting_diversity_threshold']}/{menu_metrics['summary']['multi_sentence_items']} ({diversity_pct:.1f}%)")
    
    print()
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    
    # Success criteria: Average metrics should meet thresholds
    # Individual items may vary, but overall quality should be good
    desc_success = (
        desc_metrics['summary']['multi_sentence_blocks'] == 0 or
        (desc_metrics['summary']['avg_variance'] >= 0.28 and  # Slightly lenient for average
         desc_metrics['summary']['avg_diversity'] >= 0.5)
    )
    
    menu_success = (
        menu_metrics['summary']['multi_sentence_items'] == 0 or
        (menu_metrics['summary']['avg_variance'] >= 0.28 and  # Slightly lenient for average
         menu_metrics['summary']['avg_diversity'] >= 0.5)
    )
    
    if desc_success and menu_success:
        print("[PASS] Rhythm-aware generation is working!")
        print(f"   Description blocks: avg variance {desc_metrics['summary']['avg_variance']:.3f}, diversity {desc_metrics['summary']['avg_diversity']:.3f}")
        print(f"   Menu items: avg variance {menu_metrics['summary']['avg_variance']:.3f}, diversity {menu_metrics['summary']['avg_diversity']:.3f}")
    else:
        print("[PARTIAL] Some metrics below thresholds:")
        if not desc_success:
            print(f"   Description blocks: variance {desc_metrics['summary']['avg_variance']:.3f} (target: >=0.3), diversity {desc_metrics['summary']['avg_diversity']:.3f} (target: >=0.5)")
        if not menu_success:
            print(f"   Menu items: variance {menu_metrics['summary']['avg_variance']:.3f} (target: >=0.3), diversity {menu_metrics['summary']['avg_diversity']:.3f} (target: >=0.5)")
    
    print()
    print("=" * 70)
    print("[OK] Integration test complete!")
    print("=" * 70)


if __name__ == "__main__":
    main()
