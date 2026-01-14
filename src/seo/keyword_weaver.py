"""
Natural keyword weaving into content.

Integrates keywords naturally into descriptions while maintaining readability
and ensuring keyword density stays under 2% threshold.
"""
from __future__ import annotations
from typing import Dict, Any, Optional, List
import re
from random import Random

from src.seo.chip_selector import select_seo_chips, get_semantic_cluster


def weave_keywords(
    description: str,
    primary_keyword: str,
    seo_chips: Optional[Dict[str, Any]] = None,
    persona: Optional[Dict[str, Any]] = None,
    rng: Optional[Random] = None,
    max_integrations: int = 2,
) -> str:
    """
    Weave keywords naturally into a description.
    
    Args:
        description: Original description text
        primary_keyword: Primary keyword to integrate
        seo_chips: SEO chips configuration (optional)
        persona: Persona dictionary (optional)
        rng: Random number generator (optional)
        max_integrations: Maximum number of keyword integrations
    
    Returns:
        Description with keywords naturally integrated
    """
    if not description or not primary_keyword:
        return description
    
    if rng is None:
        rng = Random()
    
    # Check current keyword density
    current_density = _calculate_keyword_density(description, primary_keyword)
    if current_density >= 0.02:  # Already at or above 2%
        return description  # Don't add more
    
    # Select SEO chips if available
    chips = []
    if seo_chips:
        chips = select_seo_chips(
            primary_keyword=primary_keyword,
            seo_chips=seo_chips,
            persona=persona,
            rng=rng,
            max_chips=max_integrations,
        )
    
    # If no chips, use primary keyword variations
    if not chips:
        # Create simple variations
        chips = _create_keyword_variations(primary_keyword)
    
    # Integrate keywords naturally
    result = description
    integrations = 0
    
    for chip in chips[:max_integrations]:
        if integrations >= max_integrations:
            break
        
        # Check density after each integration
        test_result = _integrate_keyword_naturally(result, chip, primary_keyword, rng)
        test_density = _calculate_keyword_density(test_result, primary_keyword)
        
        # Only integrate if density stays under 2%
        if test_density < 0.02:
            result = test_result
            integrations += 1
        else:
            break  # Stop if we'd exceed threshold
    
    return result


def _calculate_keyword_density(text: str, keyword: str) -> float:
    """
    Calculate keyword density as percentage of total words.
    
    Args:
        text: Text to analyze
        keyword: Keyword to count
    
    Returns:
        Density as float (0.0 to 1.0, where 0.02 = 2%)
    """
    if not text or not keyword:
        return 0.0
    
    # Tokenize text (simple word split)
    words = re.findall(r'\b\w+\b', text.lower())
    if not words:
        return 0.0
    
    # Count keyword occurrences (case-insensitive, whole word)
    keyword_lower = keyword.lower()
    keyword_words = keyword_lower.split()
    
    # Count occurrences of keyword phrase
    keyword_count = 0
    for i in range(len(words) - len(keyword_words) + 1):
        if words[i:i+len(keyword_words)] == keyword_words:
            keyword_count += 1
    
    # Calculate density
    density = keyword_count / len(words) if words else 0.0
    return density


def _create_keyword_variations(keyword: str) -> List[str]:
    """Create simple keyword variations."""
    variations = []
    
    # Add keyword as-is
    variations.append(keyword)
    
    # Try to create variations (simple)
    words = keyword.split()
    if len(words) > 1:
        # Reverse order sometimes works
        if len(words) == 2:
            variations.append(f"{words[1]} {words[0]}")
    
    return variations


def _integrate_keyword_naturally(
    text: str,
    keyword: str,
    primary_keyword: str,
    rng: Random,
) -> str:
    """
    Integrate a keyword naturally into text.
    
    Args:
        text: Original text
        keyword: Keyword to integrate
        primary_keyword: Primary keyword (for context)
        rng: Random number generator
    
    Returns:
        Text with keyword integrated
    """
    if not text or not keyword:
        return text
    
    # Check if keyword already appears
    if keyword.lower() in text.lower():
        return text  # Already present
    
    # Find natural insertion points
    sentences = re.split(r'([.!?]\s+)', text)
    if len(sentences) < 2:
        # Single sentence, append
        return f"{text} This {keyword} offers excellent value."
    
    # Insert in middle sentence (more natural)
    insertion_point = len(sentences) // 2
    if insertion_point % 2 == 0:
        insertion_point += 1  # Ensure we're at sentence boundary
    
    # Create integration phrases
    integration_phrases = [
        f" This {keyword} is perfect for",
        f" The {keyword} provides",
        f" Known for its {keyword},",
        f" Featuring {keyword},",
    ]
    
    phrase = rng.choice(integration_phrases)
    
    # Insert phrase
    if insertion_point < len(sentences):
        sentences.insert(insertion_point, phrase)
        return "".join(sentences)
    else:
        # Append at end
        return f"{text}{phrase}."


def validate_keyword_density(text: str, keyword: str, max_density: float = 0.02) -> bool:
    """
    Validate that keyword density is within acceptable limits.
    
    Args:
        text: Text to validate
        keyword: Keyword to check
        max_density: Maximum allowed density (default 0.02 = 2%)
    
    Returns:
        True if density is acceptable, False otherwise
    """
    density = _calculate_keyword_density(text, keyword)
    return density <= max_density
