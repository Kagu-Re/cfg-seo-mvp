"""
Shop-specific facts lint.
Checks that shop pages contain sufficient shop-specific facts for uniqueness.
"""
from __future__ import annotations
from typing import Dict, Any, List, Optional
from pathlib import Path
import json
import re


def count_shop_specific_facts(html: str) -> int:
    """
    Count shop-specific facts in HTML content using regex (no external deps).
    
    Facts are identified by:
    - Description blocks (front, interior, kitchen, ingredients)
    - Trait mentions (trait chips)
    - Area/location mentions (shop-meta)
    
    Args:
        html: HTML content
        
    Returns:
        Count of shop-specific facts
    """
    fact_count = 0
    
    # Count description components (<li> in description-block)
    # Pattern: <div class="description-block">...<li>...</li>...
    description_blocks = re.findall(
        r'<div[^>]*class="[^"]*description-block[^"]*"[^>]*>.*?</div>',
        html,
        flags=re.DOTALL | re.IGNORECASE
    )
    for block in description_blocks:
        # Count <li> tags in each block
        li_count = len(re.findall(r'<li[^>]*>', block, re.IGNORECASE))
        fact_count += li_count
    
    # Count trait chips (class="trait-chip")
    trait_chips = re.findall(
        r'<[^>]*class="[^"]*trait-chip[^"]*"[^>]*>',
        html,
        re.IGNORECASE
    )
    trait_count = min(len(trait_chips), 5)  # Cap at 5
    fact_count += trait_count
    
    # Count shop-meta sections (area/location)
    shop_meta = re.findall(
        r'<[^>]*class="[^"]*shop-meta[^"]*"[^>]*>',
        html,
        re.IGNORECASE
    )
    if shop_meta:
        fact_count += 1  # One fact for location/area
    
    return fact_count


def check_shop_facts(
    html_path: Path,
    min_facts: int = 3
) -> Dict[str, Any]:
    """
    Check if a shop page has sufficient shop-specific facts.
    
    Args:
        html_path: Path to HTML file
        min_facts: Minimum number of facts required
        
    Returns:
        Dict with check result
    """
    html = html_path.read_text(encoding="utf-8")
    fact_count = count_shop_specific_facts(html)
    
    passed = fact_count >= min_facts
    
    return {
        "page": str(html_path),
        "fact_count": fact_count,
        "min_required": min_facts,
        "passed": passed
    }


def check_all_shop_facts(
    pages: List[Dict[str, Any]],
    output_dir: Path,
    min_facts: int = 3
) -> Dict[str, Any]:
    """
    Check shop-specific facts for all pages.
    
    Args:
        pages: List of page metadata dicts
        output_dir: Output directory containing HTML files
        min_facts: Minimum facts required per page
        
    Returns:
        Dict with check results
    """
    failures: List[Dict[str, Any]] = []
    
    for page in pages:
        rel_path = page.get("output_path", "")
        html_path = output_dir / rel_path
        
        if not html_path.exists():
            continue  # Skip missing files (handled by other checks)
        
        result = check_shop_facts(html_path, min_facts)
        if not result["passed"]:
            failures.append({
                "page": rel_path,
                "error": "insufficient_shop_facts",
                "fact_count": result["fact_count"],
                "min_required": min_facts
            })
    
    return {
        "failures": failures,
        "failed_count": len(failures),
        "total_checked": len(pages),
        "pass": len(failures) == 0
    }
