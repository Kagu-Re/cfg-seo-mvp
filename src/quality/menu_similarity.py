"""
Menu similarity lint.
Checks that shop menus are not too similar to each other, allowing for overlap if same archetype.
"""
from __future__ import annotations
from typing import Dict, List, Any, Set, Tuple, Optional
from pathlib import Path
import json
import re
from bs4 import BeautifulSoup


def extract_menu_items(html: str) -> Set[str]:
    """
    Extract menu item names from HTML.
    
    Args:
        html: HTML content
        
    Returns:
        Set of menu item names (normalized)
    """
    soup = BeautifulSoup(html, 'html.parser')
    menu_items = set()
    
    # Find menu items - look for menu-item, menu-highlights, or signature-dish classes
    menu_elements = soup.find_all(class_=lambda x: x and (
        'menu-item' in str(x).lower() or
        'menu-highlights' in str(x).lower() or
        'signature-dish' in str(x).lower()
    ))
    
    for elem in menu_elements:
        # Try to extract item name
        # Look for h3, h4, strong, or first text node
        name_elem = elem.find(['h3', 'h4', 'strong']) or elem
        if name_elem:
            text = name_elem.get_text(strip=True)
            if text and len(text) > 3:  # Non-trivial text
                # Normalize: lowercase, remove extra spaces
                normalized = ' '.join(text.lower().split())
                menu_items.add(normalized)
    
    return menu_items


def jaccard_similarity(set1: Set[str], set2: Set[str]) -> float:
    """
    Calculate Jaccard similarity between two sets.
    
    Args:
        set1: First set
        set2: Second set
        
    Returns:
        Similarity score between 0.0 and 1.0
    """
    if not set1 and not set2:
        return 1.0  # Both empty = identical
    if not set1 or not set2:
        return 0.0  # One empty, one not = no similarity
    
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    
    return intersection / union if union > 0 else 0.0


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
        threshold: Similarity threshold (0.0-1.0), above which menus are considered too similar
        allow_same_archetype: If True, allow higher similarity if shops share archetype
        
    Returns:
        Dict with check result
    """
    html1 = html_path1.read_text(encoding="utf-8")
    html2 = html_path2.read_text(encoding="utf-8")
    
    menu1 = extract_menu_items(html1)
    menu2 = extract_menu_items(html2)
    
    similarity = jaccard_similarity(menu1, menu2)
    
    # Check if shops share archetype (by checking for common menu items)
    # If allow_same_archetype is True and similarity is high due to shared archetype items,
    # we allow higher threshold
    effective_threshold = threshold
    if allow_same_archetype and similarity > 0.5:
        # Allow slightly higher similarity for archetype overlap (e.g., 0.90 instead of 0.85)
        effective_threshold = min(0.95, threshold + 0.05)
    
    too_similar = similarity > effective_threshold
    
    return {
        "page1": str(html_path1),
        "page2": str(html_path2),
        "similarity": similarity,
        "threshold": effective_threshold,
        "too_similar": too_similar,
        "menu1_size": len(menu1),
        "menu2_size": len(menu2),
        "shared_items": len(menu1 & menu2)
    }


def check_all_menu_similarities(
    pages: List[Dict[str, Any]],
    output_dir: Path,
    threshold: float = 0.85,
    max_pairs_to_check: int = 1000
) -> Dict[str, Any]:
    """
    Check menu similarity across all shop detail pages.
    
    Args:
        pages: List of page metadata dicts (should include shop detail pages)
        output_dir: Output directory containing HTML files
        threshold: Similarity threshold (0.0-1.0)
        max_pairs_to_check: Maximum number of pairs to check (to limit computation)
        
    Returns:
        Dict with check results
    """
    failures: List[Dict[str, Any]] = []
    
    # Filter to shop detail pages only
    shop_pages = [
        p for p in pages 
        if p.get("template") == "pages/shop_detail.html" and p.get("output_path")
    ]
    
    # Limit number of comparisons to avoid O(n²) explosion
    if len(shop_pages) > 50:
        # Sample pairs intelligently: compare each page with next N pages
        comparisons = []
        for i in range(len(shop_pages)):
            for j in range(i + 1, min(i + 10, len(shop_pages))):
                if len(comparisons) >= max_pairs_to_check:
                    break
                comparisons.append((shop_pages[i], shop_pages[j]))
            if len(comparisons) >= max_pairs_to_check:
                break
        shop_page_pairs = comparisons
    else:
        # Small set: compare all pairs
        shop_page_pairs = [
            (shop_pages[i], shop_pages[j])
            for i in range(len(shop_pages))
            for j in range(i + 1, len(shop_pages))
        ]
    
    for page1, page2 in shop_page_pairs[:max_pairs_to_check]:
        html_path1 = output_dir / page1.get("output_path", "")
        html_path2 = output_dir / page2.get("output_path", "")
        
        if not html_path1.exists() or not html_path2.exists():
            continue  # Skip missing files
        
        result = check_menu_similarity(html_path1, html_path2, threshold)
        
        if result["too_similar"]:
            failures.append({
                "page1": page1.get("output_path", ""),
                "page2": page2.get("output_path", ""),
                "error": "menu_too_similar",
                "similarity": result["similarity"],
                "threshold": result["threshold"],
                "shared_items": result["shared_items"]
            })
    
    return {
        "failures": failures,
        "failed_count": len(failures),
        "total_checked": len(shop_page_pairs),
        "pass": len(failures) == 0
    }
