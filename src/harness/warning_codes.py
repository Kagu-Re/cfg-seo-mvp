"""
Warning code constants for harness validation.

Centralized location for all warning codes used across validators.
"""
from __future__ import annotations
from typing import Optional, List, Dict

# Rendering warnings (text-level)
RENDERING_KEYWORD_DOMINANCE = "rendering.keyword_dominance"
RENDERING_REPEAT_DISTANCE = "rendering.repeat_distance"
RENDERING_DUPLICATE_DENSITY = "rendering.duplicate_density"

# Rhythm warnings (text-level)
RHYTHM_SENTENCE_MONOTONY = "rhythm.sentence_monotony"
RHYTHM_PUNCTUATION_FLAT = "rhythm.punctuation_flat"

# Persuasion warnings (text-level)
PERSUASION_URGENCY_OVERUSE = "persuasion.urgency_overuse"
PERSUASION_NO_PROOF = "persuasion.no_proof"
PERSUASION_MODE_IMBALANCE = "persuasion.mode_imbalance"

# Semantic warnings (concept-level - Phase 2)
SEMANTIC_CONCEPT_DOMINANCE = "semantic.concept_dominance"
SEMANTIC_MISSING_REQUIRED = "semantic.missing_required"
SEMANTIC_FORBIDDEN_CONCEPT = "semantic.forbidden_concept"
SEMANTIC_CONFLICTING_CONCEPTS = "semantic.conflicting_concepts"
SEMANTIC_CONCEPT_DRIFT = "semantic.concept_drift"

# Warning families (for aggregation)
WARNING_FAMILIES = {
    "rendering": [
        RENDERING_KEYWORD_DOMINANCE,
        RENDERING_REPEAT_DISTANCE,
        RENDERING_DUPLICATE_DENSITY,
    ],
    "rhythm": [
        RHYTHM_SENTENCE_MONOTONY,
        RHYTHM_PUNCTUATION_FLAT,
    ],
    "persuasion": [
        PERSUASION_URGENCY_OVERUSE,
        PERSUASION_NO_PROOF,
        PERSUASION_MODE_IMBALANCE,
    ],
    "semantic": [
        SEMANTIC_CONCEPT_DOMINANCE,
        SEMANTIC_MISSING_REQUIRED,
        SEMANTIC_FORBIDDEN_CONCEPT,
        SEMANTIC_CONFLICTING_CONCEPTS,
        SEMANTIC_CONCEPT_DRIFT,
    ],
}


def get_warning_family(code: str) -> Optional[str]:
    """
    Get warning family for a warning code.
    
    Args:
        code: Warning code
    
    Returns:
        Family name ("rendering", "rhythm", "persuasion", "semantic") or None
    """
    for family, codes in WARNING_FAMILIES.items():
        if code in codes:
            return family
    return None


def get_all_codes() -> List[str]:
    """Get all warning codes."""
    all_codes = []
    for codes in WARNING_FAMILIES.values():
        all_codes.extend(codes)
    return all_codes
