"""
HTML text extraction utilities for quality checks.
Excludes menu sections to avoid false duplicate detection.
"""
from __future__ import annotations
import re
from typing import Optional


def extract_text_excluding_menu(html: str) -> str:
    """
    Extract text from HTML excluding menu sections.
    
    This function removes menu-related HTML sections before text extraction
    to avoid false positives in duplicate detection. Menu sections can make
    different shops appear similar even when their descriptions are unique.
    
    Args:
        html: HTML content as string
        
    Returns:
        Text content with menu sections removed
    """
    # Remove menu sections
    # Pattern 1: <section> containing "MENU" or "menu-grid"
    html = re.sub(
        r'<section[^>]*>.*?<h2[^>]*>.*?MENU.*?</h2>.*?</section>',
        '',
        html,
        flags=re.DOTALL | re.IGNORECASE
    )
    
    # Pattern 2: divs with menu-grid or menu-item classes
    html = re.sub(
        r'<div[^>]*class="[^"]*menu-grid[^"]*"[^>]*>.*?</div>',
        '',
        html,
        flags=re.DOTALL | re.IGNORECASE
    )
    
    # Pattern 3: menu-item divs
    html = re.sub(
        r'<div[^>]*class="[^"]*menu-item[^"]*"[^>]*>.*?</div>',
        '',
        html,
        flags=re.DOTALL | re.IGNORECASE
    )
    
    # Pattern 4: menu-highlights sections (from shop cards)
    html = re.sub(
        r'<div[^>]*class="[^"]*menu-highlights[^"]*"[^>]*>.*?</div>',
        '',
        html,
        flags=re.DOTALL | re.IGNORECASE
    )
    
    # Pattern 5: signature dish boxes (optional - they're usually unique enough)
    # But menu-highlights in cards should be removed
    
    # Now extract text from remaining HTML
    # Remove script and style tags
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', html)
    
    # Clean up whitespace
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    
    return text
