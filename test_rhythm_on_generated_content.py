"""
Test rhythm validation on actual generated content (body text with multiple sentences).

This script:
1. Extracts body text from generated pages/ads
2. Validates rhythm on multi-sentence content
3. Reports rhythm issues found in actual generated content
"""
import json
import time
import re
from pathlib import Path
from typing import Dict, Any, List

from src.harness.core import Harness
from src.harness.types import DraftBlock, Warning
from src.harness.config import load_policy_bundle
from src.harness.validators import (
    validate_all_text_level,
    validate_sentence_monotony,
    validate_punctuation_diversity,
)

LOG_PATH = Path(__file__).parent / ".cursor" / "debug.log"


def log_debug(session_id: str, run_id: str, hypothesis_id: str, location: str, 
              message: str, data: Dict[str, Any] = None):
    """Log debug information to file."""
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps({
            "sessionId": session_id,
            "runId": run_id,
            "hypothesisId": hypothesis_id,
            "location": location,
            "message": message,
            "data": data or {},
            "timestamp": int(time.time() * 1000)
        }) + "\n")


def extract_body_text_from_html(html_content: str) -> List[str]:
    """Extract body text paragraphs from HTML content."""
    # Remove script and style tags
    html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    
    # Extract text from common body text containers
    # Look for paragraphs, divs with content, etc.
    paragraphs = []
    
    # Try to find <p> tags
    p_matches = re.findall(r'<p[^>]*>(.*?)</p>', html_content, re.DOTALL | re.IGNORECASE)
    for match in p_matches:
        text = re.sub(r'<[^>]+>', '', match).strip()
        if text and len(text) > 20:  # Only meaningful paragraphs
            paragraphs.append(text)
    
    # If no paragraphs, try divs with class containing "description", "body", "content"
    if not paragraphs:
        div_matches = re.findall(r'<div[^>]*(?:class|id)=["\'](?:.*?(?:description|body|content).*?)["\'][^>]*>(.*?)</div>', 
                                html_content, re.DOTALL | re.IGNORECASE)
        for match in div_matches:
            text = re.sub(r'<[^>]+>', '', match).strip()
            if text and len(text) > 20:
                paragraphs.append(text)
    
    # Fallback: extract all text between tags
    if not paragraphs:
        # Remove all tags and get text blocks
        text = re.sub(r'<[^>]+>', ' ', html_content)
        # Split by multiple spaces/newlines
        blocks = re.split(r'\s{3,}|\n{2,}', text)
        paragraphs = [b.strip() for b in blocks if len(b.strip()) > 20]
    
    return paragraphs


def test_rhythm_on_generated_pages():
    """Test rhythm validation on actual generated page content."""
    log_debug("debug-session", "run1", "RHYTHM_CONTENT", 
              "test_rhythm_on_generated_content.py:test_rhythm_on_generated_pages",
              "Testing rhythm on generated pages")
    
    harness = Harness()
    policy = load_policy_bundle()
    
    # Find generated HTML files
    output_dirs = [
        Path("output_test_rhythm/campaigns"),  # New generation with rhythm-aware
        Path("output_test/campaigns"),  # Baseline (if exists)
        Path("output_test_with/campaigns"),  # Alternative baseline (if exists)
    ]
    
    results = []
    
    for output_dir in output_dirs:
        if not output_dir.exists():
            continue
        
        # Find all HTML files
        html_files = list(output_dir.rglob("*.html"))
        
        for html_file in html_files[:10]:  # Limit to first 10 files
            with open(html_file, "r", encoding="utf-8") as f:
                content = f.read()
            
            # Extract body text
            paragraphs = extract_body_text_from_html(content)
            
            if not paragraphs:
                continue
            
            # Test each paragraph that has multiple sentences
            for i, para in enumerate(paragraphs):
                # Count sentences
                sentences = re.split(r'[.!?]+', para)
                sentence_count = len([s for s in sentences if s.strip()])
                
                if sentence_count < 2:
                    continue  # Skip single-sentence paragraphs
                
                block = DraftBlock(
                    block_id=f"{html_file.name}_para_{i}",
                    block_type="body",
                    text=para,
                    keyword_tags=[]
                )
                
                # Validate rhythm
                warnings = harness.validate([block])
                rhythm_warnings = [w for w in warnings if w.code.startswith("rhythm")]
                
                if rhythm_warnings:
                    result = {
                        "file": html_file.name,
                        "paragraph_index": i,
                        "text_preview": para[:100] + "..." if len(para) > 100 else para,
                        "sentence_count": sentence_count,
                        "rhythm_warnings": len(rhythm_warnings),
                        "warnings": [
                            {
                                "code": w.code,
                                "severity": w.severity,
                                "score": w.score,
                                "message": w.message
                            }
                            for w in rhythm_warnings
                        ]
                    }
                    results.append(result)
                    
                    log_debug("debug-session", "run1", "RHYTHM_CONTENT",
                              "test_rhythm_on_generated_content.py:test_rhythm_on_generated_pages",
                              "Rhythm issue detected", result)
    
    return results


def test_rhythm_on_description_blocks():
    """Test rhythm validation on description blocks from shop data."""
    log_debug("debug-session", "run1", "RHYTHM_DESCRIPTIONS",
              "test_rhythm_on_generated_content.py:test_rhythm_on_description_blocks",
              "Testing rhythm on description blocks")
    
    harness = Harness()
    
    # Try to load shop data from manifest or generated files
    manifest_path = Path("output_test_rhythm/campaigns/campaign_manifest.json")
    if not manifest_path.exists():
        manifest_path = Path("output_test/campaigns/campaign_manifest.json")
    if not manifest_path.exists():
        manifest_path = Path("output_test_with/campaigns/campaign_manifest.json")
    
    if not manifest_path.exists():
        return []
    
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    
    results = []
    
    # Extract description text from shops
    shops = manifest.get("shops", [])
    for shop in shops[:5]:  # Test first 5 shops
        descriptions = shop.get("descriptions", {})
        
        # Check front, interior, kitchen, ingredients descriptions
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
                
                # Count sentences
                sentences = re.split(r'[.!?]+', text)
                sentence_count = len([s for s in sentences if s.strip()])
                
                if sentence_count < 2:
                    continue
                
                block = DraftBlock(
                    block_id=f"shop_{shop.get('place_id', 'unknown')}_{desc_type}_{i}",
                    block_type="body",
                    text=text,
                    keyword_tags=[]
                )
                
                # Validate rhythm
                warnings = harness.validate([block])
                rhythm_warnings = [w for w in warnings if w.code.startswith("rhythm")]
                
                if rhythm_warnings:
                    result = {
                        "shop_id": shop.get("place_id", "unknown"),
                        "description_type": desc_type,
                        "block_index": i,
                        "text_preview": text[:100] + "..." if len(text) > 100 else text,
                        "sentence_count": sentence_count,
                        "rhythm_warnings": len(rhythm_warnings),
                        "warnings": [
                            {
                                "code": w.code,
                                "severity": w.severity,
                                "score": w.score,
                                "message": w.message
                            }
                            for w in rhythm_warnings
                        ]
                    }
                    results.append(result)
                    
                    log_debug("debug-session", "run1", "RHYTHM_DESCRIPTIONS",
                              "test_rhythm_on_generated_content.py:test_rhythm_on_description_blocks",
                              "Rhythm issue in description", result)
    
    return results


def main():
    """Main test function."""
    print("=" * 70)
    print("RHYTHM VALIDATION ON GENERATED CONTENT")
    print("=" * 70)
    print()
    
    # Clear log file
    if LOG_PATH.exists():
        LOG_PATH.unlink()
    
    log_debug("debug-session", "run1", "MAIN", 
              "test_rhythm_on_generated_content.py:main",
              "Test started")
    
    # Test 1: Generated pages
    print("[TEST 1] Testing Rhythm on Generated HTML Pages")
    print("-" * 70)
    page_results = test_rhythm_on_generated_pages()
    
    print(f"  Files checked: {len(set(r['file'] for r in page_results))}")
    print(f"  Paragraphs with rhythm issues: {len(page_results)}")
    
    if page_results:
        print(f"\n  [FOUND] Rhythm issues detected in generated pages:")
        for result in page_results[:5]:  # Show first 5
            print(f"\n    File: {result['file']}")
            print(f"    Paragraph {result['paragraph_index']}: {result['sentence_count']} sentences")
            print(f"    Preview: {result['text_preview']}")
            print(f"    Warnings: {result['rhythm_warnings']}")
            for w in result['warnings']:
                print(f"      - {w['code']} ({w['severity']}): {w['message']}")
    else:
        print(f"\n  [OK] No rhythm issues found in generated pages")
        print(f"    (This could mean content has good rhythm, or pages don't have multi-sentence paragraphs)")
    
    print()
    
    # Test 2: Description blocks
    print("[TEST 2] Testing Rhythm on Description Blocks")
    print("-" * 70)
    desc_results = test_rhythm_on_description_blocks()
    
    print(f"  Description blocks with rhythm issues: {len(desc_results)}")
    
    if desc_results:
        print(f"\n  [FOUND] Rhythm issues detected in descriptions:")
        for result in desc_results[:5]:  # Show first 5
            print(f"\n    Shop: {result['shop_id']}")
            print(f"    Type: {result['description_type']}")
            print(f"    Sentences: {result['sentence_count']}")
            print(f"    Preview: {result['text_preview']}")
            print(f"    Warnings: {result['rhythm_warnings']}")
            for w in result['warnings']:
                print(f"      - {w['code']} ({w['severity']}): {w['message']}")
    else:
        print(f"\n  [OK] No rhythm issues found in description blocks")
        print(f"    (This could mean descriptions have good rhythm, or they're single sentences)")
    
    # Summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    
    total_issues = len(page_results) + len(desc_results)
    
    print(f"\n  Total rhythm issues found: {total_issues}")
    print(f"    - In HTML pages: {len(page_results)}")
    print(f"    - In description blocks: {len(desc_results)}")
    
    # Baseline comparison (from previous test run)
    baseline_issues = 4  # From initial test run
    if total_issues > 0:
        improvement_pct = ((baseline_issues - total_issues) / baseline_issues * 100) if baseline_issues > 0 else 0
        print(f"\n  [IMPROVEMENT] Baseline had {baseline_issues} issues")
        if improvement_pct > 0:
            print(f"    Reduction: {improvement_pct:.1f}% ({baseline_issues} -> {total_issues})")
        elif improvement_pct < 0:
            print(f"    Increase: {abs(improvement_pct):.1f}% ({baseline_issues} -> {total_issues})")
        else:
            print(f"    No change: {baseline_issues} -> {total_issues}")
        
        print(f"\n  [ACTION] Consider:")
        print(f"    - Reviewing content generation to add more sentence variety")
        print(f"    - Using repair system to fix detected rhythm issues")
        print(f"    - Adjusting rhythm thresholds if needed")
    else:
        improvement_pct = 100.0 if baseline_issues > 0 else 0
        print(f"\n  [SUCCESS] No rhythm issues detected in generated content!")
        if baseline_issues > 0:
            print(f"    Improvement: {improvement_pct:.1f}% reduction ({baseline_issues} -> 0)")
        print(f"    Note: Rhythm validators require multiple sentences to detect issues")
        print(f"    Single-sentence content (like headlines) won't trigger rhythm warnings")
    
    print(f"\n{'='*70}")
    print("[OK] Test complete!")
    print(f"[LOG] Log file: {LOG_PATH}")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
