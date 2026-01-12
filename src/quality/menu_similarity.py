"""
Menu similarity lint.
Checks that menus across shops are not too similar (allows overlap if same archetype).
"""
from __future__ import annotations
from typing import Dict, List, Any, Set, Tuple
from pathlib import Path
import json
import re
from src.quality.dedupe import jaccard


def extract_menu_text(html: str) -> str:
    """
    Extract menu text from HTML (menu items, signatures, etc.).
    
    Args:
        html: HTML content
        
    Returns:
        Plain text of menu content
    """
    # Extract menu item names and descriptions
    menu_text_parts = []
    
    # Menu highlights section
    menu_highlights = re.findall(
        r'<div[^>]*class="[^"]*menu-highlights[^"]*"[^>]*>(.*?)</div>',
        html,
        flags=re.DOTALL | re.IGNORECASE
    )
    for highlight in menu_highlights:
        # Extract text from menu items
        item_names = re.findall(
            r'<[^>]*class="[^"]*menu-item[^"]*"[^>]*>.*?<[^>]*class="[^"]*item-name[^"]*"[^>]*>(.*?)</[^>]*>',
            highlight,
            flags=re.DOTALL | re.IGNORECASE
        )
        menu_text_parts.extend(item_names)
    
    # Signature dish
    signature_dish = re.findall(
        r'<[^>]*class="[^"]*signature-dish[^"]*"[^>]*>.*?<[^>]*class="[^"]*dish-name[^"]*"[^>]*>(.*?)</[^>]*>',
        html,
        flags=re.DOTALL | re.IGNORECASE
    )
    menu_text_parts.extend(signature_dish)
    
    # Join and clean
    menu_text = ' '.join(menu_text_parts)
    # Remove HTML tags
    menu_text = re.sub(r'<[^>]+>', ' ', menu_text)
    # Normalize whitespace
    menu_text = ' '.join(menu_text.split())
    
    return menu_text.lower()


def compare_menu_similarity(menu1_text: str, menu2_text: str) -> float:
    """
    Compare similarity between two menu texts using Jaccard similarity.
    
    Args:
        menu1_text: First menu text
        menu2_text: Second menu text
        
    Returns:
        Similarity score (0.0 to 1.0)
    """
    words1 = set(menu1_text.split())
    words2 = set(menu2_text.split())
    
    # Filter out common words (a, the, with, etc.)
    common_words = {'a', 'an', 'the', 'with', 'and', 'or', 'in', 'on', 'at', 'to', 'for', 'of'}
    words1 = {w for w in words1 if w not in common_words and len(w) > 2}
    words2 = {w for w in words2 if w not in common_words and len(w) > 2}
    
    if not words1 or not words2:
        return 0.0
    
    return jaccard(words1, words2)


def check_menu_similarity(
    html_path1: Path,
    html_path2: Path,
    threshold: float = 0.85,
    allow_same_archetype: bool = True
) -> Dict[str, Any]:
    """
    Check if two shop menus are too similar.
    
    Args:
        html_path1: Path to first HTML file
        html_path2: Path to second HTML file
        threshold: Similarity threshold (0.0-1.0)
        allow_same_archetype: If True, allow higher similarity if shops share archetype
        
    Returns:
        Dict with check result
    """
    html1 = html_path1.read_text(encoding="utf-8")
    html2 = html_path2.read_text(encoding="utf-8")
    
    menu1_text = extract_menu_text(html1)
    menu2_text = extract_menu_text(html2)
    
    similarity = compare_menu_similarity(menu1_text, menu2_text)
    
    # Check if shops share archetype (if we can detect it)
    # For now, we'll use a simple heuristic: if similarity is high but shops have different names
    # TODO: Store archetype_id in shop metadata if needed
    
    passed = similarity < threshold
    
    return {
        "page1": str(html_path1),
        "page2": str(html_path2),
        "similarity": similarity,
        "threshold": threshold,
        "passed": passed
    }


def check_all_menu_similarity(
    pages: List[Dict[str, Any]],
    output_dir: Path,
    threshold: float = 0.85,
    max_checks: int = 100
) -> Dict[str, Any]:
    """
    Check menu similarity across all shop pages.
    
    Args:
        pages: List of page metadata dicts (only shop detail pages)
        output_dir: Output directory containing HTML files
        threshold: Similarity threshold (0.0-1.0)
        max_checks: Maximum number of pairs to check (to avoid O(n²) on large sets)
        
    Returns:
        Dict with check results
    """
    failures: List[Dict[str, Any]] = []
    
    # Filter to shop detail pages only
    shop_pages = [
        p for p in pages 
        if p.get("template") == "pages/shop_detail.html" or "shop_detail" in p.get("output_path", "")
    ]
    
    if len(shop_pages) < 2:
        return {
            "failures": [],
            "failed_count": 0,
            "total_checked": 0,
            "pass": True
        }
    
    # Compare pairs (limit to max_checks)
    checked = 0
    for i in range(len(shop_pages)):
        if checked >= max_checks:
            break
        for j in range(i + 1, len(shop_pages)):
            if checked >= max_checks:
                break
            
            page1 = shop_pages[i]
            page2 = shop_pages[j]
            
            rel_path1 = page1.get("output_path", "")
            rel_path2 = page2.get("output_path", "")
            
            html_path1 = output_dir / rel_path1
            html_path2 = output_dir / rel_path2
            
            if not html_path1.exists() or not html_path2.exists():
                continue
            
            result = check_menu_similarity(html_path1, html_path2, threshold)
            checked += 1
            
            if not result["passed"]:
                failures.append({
                    "page1": rel_path1,
                    "page2": rel_path2,
                    "error": "menu_too_similar",
                    "similarity": result["similarity"],
                    "threshold": threshold
                })
    
    return {
        "failures": failures,
        "failed_count": len(failures),
        "total_checked": checked,
        "pass": len(failures) == 0
    }
