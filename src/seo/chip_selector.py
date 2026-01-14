"""
SEO chip selection system with persona weighting.

Selects keyword variants, synonyms, and semantic terms based on persona preferences.
"""
from __future__ import annotations
from typing import Dict, Any, Optional, List
from random import Random


def select_seo_chips(
    primary_keyword: str,
    seo_chips: Dict[str, Any],
    persona: Optional[Dict[str, Any]] = None,
    rng: Optional[Random] = None,
    max_chips: int = 3,
) -> List[str]:
    """
    Select SEO chips (keyword variants, synonyms, semantic terms) for content.
    
    Args:
        primary_keyword: Primary keyword for the page
        seo_chips: SEO chips configuration dictionary
        persona: Persona dictionary with weights (optional)
        rng: Random number generator (optional)
        max_chips: Maximum number of chips to return
    
    Returns:
        List of selected SEO chips (keyword variants)
    """
    if not seo_chips or "keywords" not in seo_chips:
        return []
    
    if rng is None:
        rng = Random()
    
    keywords_config = seo_chips.get("keywords", {})
    
    # Find keyword entry for primary keyword
    keyword_data = keywords_config.get(primary_keyword)
    if not keyword_data:
        # Try to find partial match or return empty
        return []
    
    # Collect all available chips
    all_chips = []
    
    # Add synonyms
    synonyms = keyword_data.get("synonyms", [])
    for synonym in synonyms:
        all_chips.append(("synonym", synonym, 1.0))
    
    # Add semantic terms
    semantic_terms = keyword_data.get("semantic_terms", [])
    for term in semantic_terms:
        all_chips.append(("semantic", term, 0.8))
    
    # Add long-tail patterns (replace [area] placeholder if needed)
    long_tail = keyword_data.get("long_tail_patterns", [])
    for pattern in long_tail:
        # For now, use pattern as-is (could replace [area] with actual area)
        all_chips.append(("long_tail", pattern, 0.7))
    
    if not all_chips:
        return []
    
    # Apply persona weighting if available
    if persona:
        persona_id = persona.get("id", "")
        persona_weights = seo_chips.get("persona_weights", {}).get(persona_id, {})
        
        # Get weight for this primary keyword
        keyword_weight = persona_weights.get(primary_keyword, 1.0)
        
        # Adjust chip weights based on persona preference
        weighted_chips = []
        for chip_type, chip_text, base_weight in all_chips:
            # Boost weight if persona prefers this keyword
            adjusted_weight = base_weight * keyword_weight
            weighted_chips.append((chip_type, chip_text, adjusted_weight))
        
        all_chips = weighted_chips
    
    # Select chips using weighted random selection
    selected = []
    remaining_chips = all_chips.copy()
    
    for _ in range(min(max_chips, len(remaining_chips))):
        if not remaining_chips:
            break
        
        # Weighted selection
        total_weight = sum(weight for _, _, weight in remaining_chips)
        if total_weight == 0:
            # Fallback to uniform selection
            selected_chip = rng.choice(remaining_chips)
        else:
            # Weighted random selection
            rand_val = rng.uniform(0, total_weight)
            cumulative = 0
            selected_chip = None
            for chip in remaining_chips:
                cumulative += chip[2]
                if rand_val <= cumulative:
                    selected_chip = chip
                    break
            if selected_chip is None:
                selected_chip = remaining_chips[-1]
        
        selected.append(selected_chip[1])  # Add chip text
        remaining_chips.remove(selected_chip)
    
    return selected


def get_semantic_cluster(
    primary_keyword: str,
    seo_chips: Dict[str, Any],
) -> Optional[List[str]]:
    """
    Get semantic keyword cluster for a primary keyword.
    
    Args:
        primary_keyword: Primary keyword
        seo_chips: SEO chips configuration
    
    Returns:
        List of semantic terms in the cluster, or None
    """
    if not seo_chips:
        return None
    
    semantic_clusters = seo_chips.get("semantic_clusters", {})
    
    # Try to match keyword to a cluster
    keyword_lower = primary_keyword.lower()
    
    for cluster_name, cluster_terms in semantic_clusters.items():
        # Check if any cluster term matches the keyword
        for term in cluster_terms:
            if term.lower() in keyword_lower or keyword_lower in term.lower():
                return cluster_terms
    
    return None
